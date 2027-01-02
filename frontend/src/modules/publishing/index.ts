/**
 * `publishing` — bounded-context public contract.
 *
 * Owns the blog + distribution (Instagram/carousel publishing) + scheduling
 * surface migrated from the legacy `features/blog` and `features/publish`
 * folders. This barrel is the ONLY import surface for cross-context and `app/`
 * consumers; everything else under `modules/publishing/**` is internal.
 *
 * Glossary: the rejected name `CarouselArticle` is NOT used; canonical =
 * `BlogPost (origin = carousel)`. The v1 carousel-blog hooks were deleted (the
 * public `/blog` listing reads the public API directly).
 *
 * See `src/modules/README.md` for the public-contract convention.
 */

export type {
  BlogPost,
  BlogPostCreatePayload,
  BlogPostUpdatePayload,
} from "./blog/types";
export type {
  BlogPostMutationErrorCode,
  BlogPostOrigin,
  BlogPostStatus,
} from "./blog/constants";
export {
  BLOG_POST_ERR_CAROUSEL_DELETE_BLOCKED,
  BLOG_POST_ERR_SLUG_CONFLICT,
  BLOG_POST_ERR_VALIDATION,
  BLOG_POST_ERR_VERSION_CONFLICT,
  BLOG_POST_ORIGIN_CAROUSEL,
  BLOG_POST_ORIGIN_STANDALONE,
  BLOG_POST_ORIGINS,
  BLOG_POST_STATUSES,
  BlogPostMutationError,
  toBlogPostOrigin,
  toBlogPostStatus,
} from "./blog/constants";
export type {
  BlogAiSuggestResult,
  BlogAiImproveResult,
  VoiceScoreResult,
  RubricEvaluationResult,
  ContentSource,
  SlideValidationViolation,
  SlideValidationReport,
  LocalizedSlideReview,
  SlideImagePrompt,
  WorkflowPhaseStatus,
  EditorialWorkflowState,
} from "./blog/types-ai";

export { useBlogPosts } from "./blog/hooks/use-blog-posts";
export { useCarouselPublicPostHref } from "./blog/hooks/use-carousel-public-post-href";
export { useBlogPostEditor } from "./blog/hooks/use-blog-post-editor";
export type {
  BlogEditorData,
  BlogPostFilters,
  BlogReviewActions,
  UseBlogPostEditorResult,
} from "./blog/hooks/types";
export { useBlogEditorActions } from "./blog/hooks/use-blog-editor-actions";
export { useBlogEditorData } from "./blog/hooks/use-blog-editor-data";
export { useBlogReviewActions } from "./blog/hooks/use-blog-review-actions";
export { useUnsavedChangesGuard } from "./blog/hooks/use-unsaved-changes-guard";
export { activeDocument, applySuggestion } from "./blog/lib/editor-document";
export {
  BLOG_EXCERPT_MAX_LENGTH,
  BLOG_TITLE_MAX_LENGTH,
} from "./blog/editor-content";
export type {
  BlogEditorFieldError,
  BlogEditorValidation,
} from "./blog/editor-content";
export { useBlogAi } from "./blog/hooks/use-blog-ai";

export { BlogGenerationStatus } from "./blog/generation/blog-generation-status";
export { OpenBlogEditorButton } from "./blog/generation/open-blog-editor-button";
export { generateStandaloneBlogPost } from "./blog/generation/generation-requests";
export { isGenerationInProgress } from "./blog/generation/generation-state";
export {
  GENERATION_TOPIC_MAX_CHARS,
  GENERATION_TOPIC_MIN_CHARS,
} from "./blog/generation/generation-constants";

export { NeonBlogPostCard } from "./blog/components/listing/neon-blog-post-card";
export type { NeonBlogPostCardComponentProps } from "./blog/components/listing/types";

export { AiSuggestionPanel } from "./blog/components/ai-suggestion-panel";
export { EditorErrorNotice } from "./blog/components/editor-error-notice";
export {
  snapshotText,
  VersionHistorySidebar,
} from "./blog/components/version-history-sidebar";
export { BlogSectionEditor } from "./blog/components/section-editor/blog-section-editor";
export { MigrationBanner } from "./blog/components/section-editor/migration-banner";
export { ReviewBar } from "./blog/components/section-editor/review-bar";
export { VoiceScore } from "./blog/components/section-editor/voice-score";
export type { SectionSelection } from "./blog/components/section-editor/types";
export type { BlogPostVersion } from "./blog/components/types";

export { BackLink } from "./blog/components/public-post/back-link";
export { BlogLanguageSwitch } from "./blog/components/public-post/blog-language-switch";
export { BlogPostContent } from "./blog/components/public-post/blog-post-content";
export { BlogPostHeader } from "./blog/components/public-post/blog-post-header";
export { BlogPostHero } from "./blog/components/public-post/blog-post-hero";
export { PublicCoverImage } from "./blog/components/public-post/public-cover-image";

export {
  usePublishInstagram,
  type InstagramPublishResponse,
} from "./distribution/hooks/use-publish";
export { usePublishChat } from "./distribution/hooks/use-publish-chat";
export { useInstagramSchedule } from "./distribution/hooks/use-instagram-schedule";
export type { UsePublishChatReturn } from "./distribution/hooks/types";
export {
  useRepublishCarousel,
  type RepublishCarouselResponse,
} from "./distribution/hooks/use-republish-carousel";

export { CompanyInstagramPage } from "./company-instagram/components/company-instagram-page";
export { CompanyInstagramNotice } from "./company-instagram/components/connection-notice";
export { CarouselInstagramBlock } from "./company-instagram/components/carousel-instagram-block";
export {
  ChannelBlock,
  ChannelStatus,
  TextButton,
} from "./distribution/components/review/channel-block";
export { FilesBlock } from "./distribution/components/review/files-block";
export { InstagramBlock } from "./distribution/components/review/instagram-block";
export { LinkedInBlock } from "./distribution/components/review/linkedin-block";
export { ReviewTexts } from "./distribution/components/review/review-texts";
export { SiteBlock } from "./distribution/components/review/site-block";
export { SlideStage } from "./distribution/components/review/slide-stage";
export { UnsavedTextsGuard } from "./distribution/components/review/unsaved-texts-guard";
export {
  carouselFiles,
  type CarouselFiles,
} from "./distribution/lib/carousel-files";
export type { ViewerLanguage } from "./distribution/types";
export type { RenderPromptSuggestions } from "./distribution/components/types";
export {
  useSaveCarouselCopy,
  type CarouselCopyResponse,
} from "./distribution/hooks/use-save-carousel-copy";
export type {
  CarouselCopyTexts,
  CopyEditor,
  CopyHistory,
} from "./distribution/hooks/types";
export { COPY_FIELDS } from "./distribution/lib/copy-editor-state";
export { useMakeFiles } from "./distribution/hooks/use-make-files";
export { useSlidesMadeAgain } from "./distribution/hooks/use-slides-made-again";
export type { RefreshFilesDeps } from "./distribution/hooks/types";
export { useCopySave } from "./distribution/hooks/use-copy-save";
export { useCopyHistory } from "./distribution/hooks/use-copy-history";
export { useCopyEditor } from "./distribution/hooks/use-copy-editor";
export {
  CaptionEditor,
  countHashtags,
} from "./distribution/components/caption-editor";
export { RegenerateStrategySection } from "./distribution/components/regenerate-strategy-section";
export { CoverPickerSection } from "./distribution/components/cover-picker-section";
export { SavedCoverChoice } from "./distribution/components/saved-cover-choice";
export { savedCoverKeys } from "./distribution/hooks/use-saved-covers";
export { useStartCoverGeneration } from "./distribution/hooks/use-cover-generation";
export { apiErrorCode } from "./distribution/hooks/use-cover-generate-form";
export { generationErrorKey } from "./distribution/components/cover-generate-parts";

export { mergePublishProjectWithWorkflow } from "./distribution/lib/merge-publish-project";
export type { RegenerateStrategySectionProps } from "./distribution/types";
