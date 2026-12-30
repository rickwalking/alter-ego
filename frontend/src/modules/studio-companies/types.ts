import type {
  Companies,
  CompanyLimits,
  Invitation,
  InvitationLink,
  SeenCompany,
  StudioAnswers,
  WaitingCompany,
} from "@/schemas/studio-companies";

/** A limit that is a number. */
export type AmountField = Exclude<keyof CompanyLimits, "autopilot" | "paused">;

/** Limits an invitation can start with. */
export type LimitsPreset = "test" | "normal";

export interface UsageProps {
  label: string;
  used: number;
  limit: number | null;
}

export interface CompanyRowProps {
  company: SeenCompany;
  /** The ceiling of every company together, which has no people. */
  together?: boolean;
}

export interface WaitingRowProps {
  waiting: WaitingCompany;
  /** The address the link starts with; null is the one the owner is on. */
  studioAddress: string | null;
}

export interface CompaniesPageProps {
  studioAddress: string | null;
}

export interface CompaniesListProps extends CompaniesPageProps {
  seen: Companies;
}

export interface AmountInputProps {
  id: string;
  label: string;
  value: number | null;
  /** What the field returns to when it gets a limit again. */
  first: number;
  onChange: (value: number | null) => void;
}

export interface LimitFieldsProps {
  limits: CompanyLimits;
  onChange: (limits: CompanyLimits) => void;
  /** What was used, where there is something to tell. */
  company?: SeenCompany;
  /** The limits of all together have neither people nor autopilot. */
  together?: boolean;
}

export interface CompanyLimitsProps {
  companyKey: string;
}

export interface LimitsFormProps {
  company: SeenCompany;
}

export interface PauseProps {
  company: SeenCompany;
}

export interface InvitationLinkBoxProps {
  link: InvitationLink;
  studioAddress: string | null;
}

export interface NewInvitation {
  name: string;
  email: string;
  limits: CompanyLimits;
}

export interface StudioFieldsProps {
  answers: StudioAnswers;
  onChange: (answers: StudioAnswers) => void;
}

export interface TextAnswerProps {
  id: string;
  label: string;
  value: string;
  length: { min: number; max: number };
  hint?: string;
  required?: boolean;
  onChange: (value: string) => void;
}

export interface ColorFieldProps {
  colors: StudioAnswers["colors"];
  onChange: (colors: StudioAnswers["colors"]) => void;
}

export interface SlideExampleProps {
  answers: StudioAnswers;
}

export interface GuestSetupProps {
  invitation: Invitation;
  token: string;
}

export interface StudioSettingsFormProps {
  stored: StudioAnswers;
}

export interface Setup {
  answers: StudioAnswers;
  password: string;
}
