import type {
  CompanyInstagram,
  CompanyPublication,
  InstagramAccount,
} from "@/schemas/company-instagram";

/** A token somebody pasted, and the account the page showed for it. */
export interface SentToken {
  token: string;
  accountId: string;
}

export interface CodeProps {
  /** The API's code of what is in the way. */
  code: string;
}

export interface ConnectFormProps {
  /** Replaces a connection, so there is a way back. */
  onCancel?: () => void;
  onConnected: () => void;
}

export interface FoundAccountProps {
  account: InstagramAccount;
  pending: boolean;
  onConnect: () => void;
  onOther: () => void;
}

export interface ConnectionProps {
  connection: CompanyInstagram;
}

export interface ConnectedProps extends ConnectionProps {
  onReplace: () => void;
}

export interface CarouselInstagramProps {
  projectId: string;
  /** The texts have edits that are not saved. */
  unsaved: boolean;
}

export interface PublicationProps {
  publication: CompanyPublication;
}

export interface PublicationActionsProps extends PublicationProps {
  projectId: string;
  unsaved: boolean;
}

export interface PublicationButtonsProps extends Pick<
  PublicationActionsProps,
  "publication" | "unsaved"
> {
  /** What was asked for and has no answer yet. */
  pending: "now" | "cancel" | null;
  onNow: () => void;
  onPlan: () => void;
  onCancel: () => void;
}

export interface PlanFormProps {
  pending: boolean;
  onPlan: (at: string) => void;
  onClose: () => void;
}
