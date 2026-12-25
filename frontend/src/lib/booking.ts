import {
  SERVICE_CATALOG,
  SERVICE_PARAM,
  UNSURE,
  type ServiceChoice,
} from "@/constants/service-catalog";

const SECURE_PROTOCOL = "https:";

/** Cal.com, or the subdomain of an organization on it. */
const SCHEDULER_HOST = /^([\w-]+\.)?cal\.com$/;

/** Whether an address belongs to the scheduler, over https. */
export function isSchedulerAddress(address: string): boolean {
  if (!URL.canParse(address)) {
    return false;
  }
  const { protocol, hostname } = new URL(address);
  return protocol === SECURE_PROTOCOL && SCHEDULER_HOST.test(hostname);
}

/** The service a booking link names, or `unsure` for anything else. */
export function selectedService(
  value: string | string[] | undefined,
): ServiceChoice {
  return SERVICE_CATALOG.find(({ id }) => id === value)?.id ?? UNSURE;
}

/**
 * The scheduler's address with the chosen service filled in, or null when
 * `SCHEDULER_URL` is not an https address of Cal.com, the scheduler the page and
 * the privacy policies name. The service is the only thing the site adds: the
 * scheduler has a booking question with the identifier `service`. Server only:
 * the setting is a runtime variable of the container.
 */
export function schedulerLink(choice: ServiceChoice): string | null {
  const setting = process.env.SCHEDULER_URL?.trim();
  if (!setting || !isSchedulerAddress(setting)) {
    return null;
  }
  const link = new URL(setting);
  link.searchParams.set(SERVICE_PARAM, choice);
  return link.href;
}
