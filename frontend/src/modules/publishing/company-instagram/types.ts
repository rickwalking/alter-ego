import type {
  CompanyInstagram,
  CompanyPublication,
  Insured,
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

export interface CompanyRefusalProps extends CodeProps {
  /** The facts an insurance company still has to state. */
  missing: readonly string[];
}

export interface InsuredProps {
  insured: Insured;
}

export interface InsurerApprovalProps extends InsuredProps {
  projectId: string;
  unsaved: boolean;
  /** Recording the approval publishes, because the company turned that on. */
  publishes: boolean;
}

export interface GivenInsurerApproval {
  content: string;
  approvedOn: string;
  proof: File;
}

export interface RecordedProps extends InsuredProps {
  projectId: string;
}

export interface ApprovalFormProps extends InsuredProps {
  unsaved: boolean;
  publishes: boolean;
  pending: boolean;
  onRecord: (given: GivenInsurerApproval) => void;
}

export interface ProofFieldProps {
  file: File | null;
  onChange: (file: File | null) => void;
}

/** What goes out, as the question before it shows it. */
export interface PostPreview {
  /** The address of the first slide in Portuguese; null when there is none. */
  cover: string | null;
  caption: string;
}

export interface ConfirmPublicationProps extends PostPreview {
  account: string;
  onConfirm: () => void;
  onClose: () => void;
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

export interface CarouselInstagramProps extends PostPreview {
  projectId: string;
  /** The texts have edits that are not saved. */
  unsaved: boolean;
}

export interface PublicationProps {
  publication: CompanyPublication;
}

export interface PublicationActionsProps extends PublicationProps, PostPreview {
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
