Feature: Per-field validation errors and manual fixes on the review forms (AE-0403)
  As a carousel owner fixing slide copy by hand
  I want each validation error shown on the field that caused it, a summary at
  the bottom of each slide form, and a button to submit my manual fixes
  So that I know exactly what to fix and can re-submit without approving

  # Backend: backend/tests/features/review_form_field_errors_ae0403.feature
  # Tests:
  #   src/modules/editorial/workspace/field-errors-i18n.test.ts

  Background:
    Given a carousel slide 9 whose EN body breaks "emphasis_markup_invalid"

  Scenario: A length violation names its limit
    Given the backend says "body exceeds max 220 characters (got 300)" for "body_too_long"
    Then the field message reads "Main text too long (max 220 characters)"

  Scenario: Every field-error message exists in pt and en
    Then each field-error i18n key exists in both locale files
