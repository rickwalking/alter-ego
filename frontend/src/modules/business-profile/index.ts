/**
 * `business-profile`: the profile this deployment serves, read only.
 *
 * This barrel is the only import surface for other modules and `app/`.
 */

export {
  useBusinessProfile,
  usePublicationAllowed,
} from "./hooks/use-business-profile";
