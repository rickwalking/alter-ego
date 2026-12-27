"""``ImageGenerationService`` backed by the Grok Bot webhook.

One call: create a pending job, POST the webhook, poll Postgres until the
callback lands (any worker may receive it), then write the image fitted to
the configured size as PNG. Every failure raises ``ImageBridgeJobError``, a
``RuntimeError``, the same contract as ``OpenAIImageService``.

``edit_image`` runs the same job as an OpenAI ``images.edit``-shaped body
whose ``image`` are links to the owner's photos (contract section 2.4, a
slide-1 cover; the Grok Bot fetches them with the callback token) and returns
the image fitted to the cover size as PNG. Its ``claim`` runs once a slot is
free and can cancel the job before anything is sent. ``edit_picture`` does the
same with one picture we drew ourselves.
"""

from __future__ import annotations

import asyncio
import hashlib
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4, uuid5

import structlog

from rag_backend.domain.constants.cover_generation import COVER_GENERATION_SIZE
from rag_backend.domain.models.carousel_run import current_run_context
from rag_backend.domain.models.cover_generation import (
    CoverEditJob,
    CoverJobCancelledError,
)
from rag_backend.domain.models.picture_edit import PictureEdit
from rag_backend.domain.protocols import EditingImageService
from rag_backend.modules.generation_queue.events_public import (
    EVENT_IMAGE_JOB_REUSED,
    EVENT_IMAGE_JOB_STARTED,
    EVENT_IMAGE_JOB_SUCCEEDED,
    OUTCOME_REUSED,
    OUTCOME_RUNNING,
    OUTCOME_SUCCEEDED,
    set_generation_event_project,
)
from rag_backend.modules.image_bridge.application.generation_events import (
    ImageJobObservation,
    record_image_job,
    record_terminal_image_job,
)
from rag_backend.modules.image_bridge.constants import (
    CALLBACK_URL_TEMPLATE,
    CONTENT_TYPE_CAROUSEL,
    CONTENT_TYPE_COVER,
    DEFAULT_IMAGE_MODEL,
    DEFAULT_IMAGE_SIZE,
    DEFAULT_MAX_CONCURRENCY,
    DEFAULT_TIMEOUT_SECONDS,
    EDIT_REQUEST_SIZE,
    ERR_JOB_CANCELLED,
    ERR_JOB_EXPIRED,
    ERR_JOB_FAILED,
    ERR_JOB_MISSING,
    ERR_JOB_NO_IMAGE,
    ERROR_CODE_WEBHOOK_FAILED,
    INPUT_URL_TEMPLATE,
    JOB_ID_NAMESPACE,
    LOG_JOB_REUSED,
    LOG_JOB_STARTED,
    LOG_JOB_SUCCEEDED,
    LOG_WEBHOOK_FAILED,
    POLL_INTERVAL_SECONDS,
    URL_TRAILING_SLASH,
)
from rag_backend.modules.image_bridge.domain.exceptions import (
    ImageBridgeJobError,
    InvalidCallbackImageError,
    WebhookDeliveryError,
)
from rag_backend.modules.image_bridge.domain.models import (
    ImageBridgeJob,
    ImageBridgeJobStatus,
    ImageSize,
    JobDeadline,
    JobFailure,
    WebhookRequest,
    job_metadata,
)
from rag_backend.modules.image_bridge.domain.ports import (
    BridgeClock,
    GrokBotWebhook,
    ImageBridgeJobRepository,
    ImageCodec,
    NormalizeRequest,
)
from rag_backend.modules.image_bridge.domain.tokens import (
    new_callback_token,
    token_digest,
)

logger = structlog.get_logger()


@dataclass(frozen=True)
class GrokBotImageConfig:
    """Tunables of the waiter. ``callback_base_url`` is the public origin."""

    callback_base_url: str
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS
    max_concurrency: int = DEFAULT_MAX_CONCURRENCY
    poll_interval_seconds: float = POLL_INTERVAL_SECONDS
    size: str = DEFAULT_IMAGE_SIZE
    model: str = DEFAULT_IMAGE_MODEL


@dataclass(frozen=True)
class GrokBotImageDeps:
    """Ports the waiter needs."""

    repository: ImageBridgeJobRepository
    webhook: GrokBotWebhook
    codec: ImageCodec
    clock: BridgeClock


@dataclass(frozen=True)
class _JobSpec:
    """What one job asks the Grok Bot for."""

    prompt: str
    model: str
    size: str
    project_id: str | None
    content_type: str = CONTENT_TYPE_CAROUSEL
    images: tuple[str, ...] = field(default_factory=tuple)
    job_id: UUID | None = None
    claim: Callable[[], Awaitable[bool]] | None = None
    reusable: bool = False


@dataclass(frozen=True)
class _StartedJob:
    job: ImageBridgeJob
    token: str


class GrokBotImageService(EditingImageService):
    """Generates one image per call through an async Grok Bot job."""

    def __init__(self, deps: GrokBotImageDeps, config: GrokBotImageConfig) -> None:
        self._deps = deps
        self._config = config
        self._size = ImageSize.parse(config.size)
        self._slots = asyncio.Semaphore(config.max_concurrency)

    async def generate_image(
        self, prompt: str, output_path: str, size: str | None = None
    ) -> str:
        """Run one bridge job and write its normalized image to ``output_path``."""
        run = current_run_context()
        wanted = ImageSize.parse(size) if size else self._size
        spec = _JobSpec(
            prompt=prompt,
            model=self._config.model,
            size=size or self._config.size,
            project_id=run.project_id if run is not None else None,
            job_id=image_job_id(output_path, prompt),
            reusable=True,
        )
        image = await self._run(spec)
        request = NormalizeRequest(image, wanted.width, wanted.height)
        png = await asyncio.to_thread(self._deps.codec.normalize, request)
        await asyncio.to_thread(_write_file, output_path, png)
        return output_path

    async def edit_image(self, job: CoverEditJob) -> bytes:
        """Run one image-edit job with the reference photos; the cover as PNG."""
        spec = _JobSpec(
            prompt=job.prompt,
            model=self._config.model,
            size=EDIT_REQUEST_SIZE,
            project_id=job.project_id,
            content_type=CONTENT_TYPE_COVER,
            images=self._links(job.job_id, job.photo_count),
            job_id=job.job_id,
            claim=job.claim,
        )
        return await self._edited(spec, COVER_GENERATION_SIZE)

    async def edit_picture(self, edit: PictureEdit) -> bytes:
        """Run one image-edit job with the picture itself; the changed one as PNG."""
        spec = _JobSpec(
            prompt=edit.prompt,
            model=self._config.model,
            size=edit.size,
            project_id=edit.project_id,
            images=self._links(edit.job_id, 1),
            job_id=edit.job_id,
        )
        return await self._edited(spec, edit.size)

    def _links(self, job_id: UUID, count: int) -> tuple[str, ...]:
        base = self._config.callback_base_url.rstrip(URL_TRAILING_SLASH)
        return tuple(
            INPUT_URL_TEMPLATE.format(base=base, job_id=job_id, index=index)
            for index in range(count)
        )

    async def _edited(self, spec: _JobSpec, wanted: str) -> bytes:
        image, size = await self._run(spec), ImageSize.parse(wanted)
        request = NormalizeRequest(image, size.width, size.height)
        try:
            return await asyncio.to_thread(self._deps.codec.normalize, request)
        except InvalidCallbackImageError as exc:
            raise ImageBridgeJobError(str(exc)) from exc

    async def _run(self, spec: _JobSpec) -> bytes:
        """One job under a concurrency slot; ``spec.claim`` may cancel it first."""
        if spec.project_id is not None:
            set_generation_event_project(spec.project_id)
        async with self._slots:
            if spec.claim is not None and not await spec.claim():
                raise CoverJobCancelledError(ERR_JOB_CANCELLED)
            job = await self._start(spec)
            return await self._wait(job)

    async def _start(self, spec: _JobSpec) -> ImageBridgeJob:
        """Start a job, or wait on the one a previous attempt already started.

        A carousel image's job id is derived from its path and prompt, so a phase
        re-run after its worker died finds the job still pending for the same
        image and waits for it instead of asking the Grok Bot (or paying the
        fallback) again.
        """
        now = self._deps.clock.now()
        await self._deps.repository.sweep(now)
        existing = await self._existing(spec)
        if existing is not None and _still_pending(existing, now):
            logger.info(LOG_JOB_REUSED, bridge_job_id=str(existing.id))
            await record_image_job(
                ImageJobObservation(
                    event_type=EVENT_IMAGE_JOB_REUSED,
                    job=existing,
                    outcome=OUTCOME_REUSED,
                    occurred_at=now,
                    model=spec.model,
                )
            )
            return existing
        started = self._new_job(
            spec if existing is None else replace(spec, job_id=None)
        )
        await self._deps.repository.create(started.job)
        try:
            await self._deps.webhook.deliver(self._webhook_request(started, spec))
        except WebhookDeliveryError as exc:
            await self._fail_delivery(started.job, exc)
            raise ImageBridgeJobError(str(exc)) from exc
        logger.info(LOG_JOB_STARTED, bridge_job_id=str(started.job.id))
        await record_image_job(
            ImageJobObservation(
                event_type=EVENT_IMAGE_JOB_STARTED,
                job=started.job,
                outcome=OUTCOME_RUNNING,
                occurred_at=self._deps.clock.now(),
                model=spec.model,
            )
        )
        return started.job

    async def _existing(self, spec: _JobSpec) -> ImageBridgeJob | None:
        if not spec.reusable or spec.job_id is None:
            return None
        return await self._deps.repository.get(spec.job_id)

    def _new_job(self, spec: _JobSpec) -> _StartedJob:
        now = self._deps.clock.now()
        token = new_callback_token()
        job = ImageBridgeJob(
            id=spec.job_id or uuid4(),
            status=ImageBridgeJobStatus.PENDING,
            size=spec.size,
            token_sha256=token_digest(token),
            created_at=now,
            expires_at=now + timedelta(seconds=self._config.timeout_seconds),
        )
        return _StartedJob(job=job, token=token)

    def _webhook_request(self, started: _StartedJob, spec: _JobSpec) -> WebhookRequest:
        base = self._config.callback_base_url.rstrip(URL_TRAILING_SLASH)
        return WebhookRequest(
            job_id=started.job.id,
            model=spec.model,
            prompt=spec.prompt,
            size=spec.size,
            callback_url=CALLBACK_URL_TEMPLATE.format(base=base, job_id=started.job.id),
            callback_token=started.token,
            expires_at=started.job.expires_at,
            metadata=job_metadata(spec.project_id, spec.content_type),
            images=spec.images,
        )

    async def _fail_delivery(
        self, job: ImageBridgeJob, exc: WebhookDeliveryError
    ) -> None:
        logger.warning(LOG_WEBHOOK_FAILED, bridge_job_id=str(job.id), reason=str(exc))
        failure = JobFailure(
            job.id, ERROR_CODE_WEBHOOK_FAILED, str(exc), self._deps.clock.now()
        )
        await self._deps.repository.fail(failure)
        await record_terminal_image_job(
            job, ERROR_CODE_WEBHOOK_FAILED, self._deps.clock.now()
        )

    async def _wait(self, started: ImageBridgeJob) -> bytes:
        while True:
            job = await self._deps.repository.get(started.id)
            if job is None:
                await self._record_terminal(started, "job_missing")
                raise ImageBridgeJobError(ERR_JOB_MISSING.format(job_id=started.id))
            image = await self._settle(job)
            if image is not None:
                elapsed = self._deps.clock.now() - started.created_at
                logger.info(
                    LOG_JOB_SUCCEEDED,
                    bridge_job_id=str(job.id),
                    wait_seconds=round(elapsed.total_seconds(), 1),
                )
                await record_image_job(
                    ImageJobObservation(
                        event_type=EVENT_IMAGE_JOB_SUCCEEDED,
                        job=job,
                        outcome=OUTCOME_SUCCEEDED,
                        occurred_at=self._deps.clock.now(),
                        duration_ms=max(0, round(elapsed.total_seconds() * 1000)),
                    )
                )
                return image
            await self._deps.clock.sleep(self._config.poll_interval_seconds)

    async def _settle(self, job: ImageBridgeJob) -> bytes | None:
        """The image when done; ``None`` to keep polling; raise on failure.

        When the callback won the race with the deadline, the result is read on
        the next poll.
        """
        if job.status is ImageBridgeJobStatus.SUCCEEDED:
            try:
                return await self._take(job.id)
            except ImageBridgeJobError:
                await self._record_terminal(job, "no_image")
                raise
        if job.status is ImageBridgeJobStatus.FAILED:
            await self._record_terminal(job, job.error_code)
            raise ImageBridgeJobError(
                ERR_JOB_FAILED.format(
                    job_id=job.id, code=job.error_code, message=job.error_message or ""
                )
            )
        if job.status is ImageBridgeJobStatus.EXPIRED:
            await self._record_terminal(job, job.status.value)
            raise self._expired(job.id)
        now = self._deps.clock.now()
        if not job.is_overdue(now):
            return None
        if await self._deps.repository.expire(JobDeadline(job_id=job.id, at=now)):
            await self._record_terminal(job, ImageBridgeJobStatus.EXPIRED.value)
            raise self._expired(job.id)
        return None

    async def _record_terminal(
        self, job: ImageBridgeJob, error_code: str | None
    ) -> None:
        now = self._deps.clock.now()
        await record_terminal_image_job(job, error_code, now)

    async def _take(self, job_id: UUID) -> bytes:
        image = await self._deps.repository.take_image(job_id)
        if image is None:
            raise ImageBridgeJobError(ERR_JOB_NO_IMAGE.format(job_id=job_id))
        return image

    def _expired(self, job_id: UUID) -> ImageBridgeJobError:
        return ImageBridgeJobError(
            ERR_JOB_EXPIRED.format(job_id=job_id, seconds=self._config.timeout_seconds)
        )


def image_job_id(output_path: str, prompt: str) -> UUID:
    """The same job id for the same image path and prompt."""
    digest = hashlib.sha256(prompt.encode()).hexdigest()
    return uuid5(JOB_ID_NAMESPACE, f"{output_path}|{digest}")


def _still_pending(job: ImageBridgeJob, now: datetime) -> bool:
    return job.status is ImageBridgeJobStatus.PENDING and not job.is_overdue(now)


def _write_file(output_path: str, data: bytes) -> None:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
