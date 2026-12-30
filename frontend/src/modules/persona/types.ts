/**
 * Persona Profile Types
 */

export interface ToneAttributes {
  formal: number;
  conversational: number;
  humorous: number;
}

/** How a persona signs its carousels; an empty text is left out of them. */
export interface PersonaIdentity {
  name: string;
  handle: string;
  website: string;
  /** An address that holds the picture. */
  photo: string | null;
  /** By language and goal. */
  closing: Partial<Record<string, Partial<Record<string, string>>>>;
}

export interface PersonaProfile {
  id: string;
  name: string;
  description?: string | null;
  tone_attributes: ToneAttributes;
  writing_samples: string[];
  forbidden_phrases: string[];
  preferred_phrases: string[];
  sentence_structure_preferences?: string | null;
  paragraph_style?: string | null;
  opinion_expression?: string | null;
  expertise_areas: string[];
  public_identity?: PersonaIdentity | null;
  created_at: string;
  updated_at: string;
  version: number;
}

export interface PersonaCreatePayload {
  name: string;
  description?: string | null;
  tone_attributes?: ToneAttributes | null;
  writing_samples?: string[];
  forbidden_phrases?: string[];
  preferred_phrases?: string[];
  sentence_structure_preferences?: string | null;
  paragraph_style?: string | null;
  opinion_expression?: string | null;
  expertise_areas?: string[];
  public_identity?: PersonaIdentity | null;
}

export interface PersonaUpdatePayload {
  name?: string | null;
  description?: string | null;
  tone_attributes?: ToneAttributes | null;
  writing_samples?: string[] | null;
  forbidden_phrases?: string[] | null;
  preferred_phrases?: string[] | null;
  sentence_structure_preferences?: string | null;
  paragraph_style?: string | null;
  opinion_expression?: string | null;
  expertise_areas?: string[] | null;
  public_identity?: PersonaIdentity | null;
}

export interface FeedbackPayload {
  original_text: string;
  corrected_text: string;
  context: string;
}
