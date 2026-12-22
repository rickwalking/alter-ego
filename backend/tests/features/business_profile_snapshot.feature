Feature: Frozen business profile
  Each carousel keeps the business profile it was created with, so editing a
  profile file never changes a carousel already in progress. The server picks the
  profile; one deployment never generates or publishes another company's carousel.

  Scenario: A new carousel stores the deployment's profile
    Given the personal deployment
    When a carousel is created with the same request as before
    Then it stores the key pedro, the full profile and its content hash

  Scenario: Resume uses the original profile
    Given a paused carousel created with a seguros-de-vida snapshot
    And the profile file has since changed
    When the carousel resumes
    Then the carousel reads the stored snapshot

  Scenario: A profile stored by an earlier release still reads
    Given the profiles stored by the first release with profiles
    When this release reads them
    Then each one is read without a change

  Scenario: Old carousels keep working
    Given a carousel created before this change
    When it is resumed
    Then it resolves to pedro and its row is not rewritten

  Scenario: Mode not offered by the profile
    Given the seguros-de-vida profile
    When a pov carousel is requested
    Then the request fails with 422 and nothing is created

  Scenario: The client cannot choose the profile
    When a create request names a business profile
    Then the request fails with 422 and nothing is created

  Scenario: Another company's carousel is refused
    Given a carousel stored with a profile this deployment does not serve
    When it is started, resumed, re-driven, edited by the chat tools, rendered, exported or published
    Then it is refused before any model call or write

  Scenario: A changed snapshot is refused
    Given a carousel whose stored profile was edited by hand
    When its profile is read
    Then it is refused instead of used

  Scenario: A refused carousel does not hold up the ones behind it
    Given an overdue carousel this deployment does not serve and one it does
    When the republish or publish worker runs twice
    Then the served carousel is handled and the refused one is only logged

  Scenario: A stored profile this release cannot read is refused
    Given a carousel whose stored profile lacks a field this release needs
    When its profile is read
    Then it is refused with a stable code

  Scenario: Every way to create a carousel stores the profile
    Given the code that creates carousels
    Then each place stamps the deployment's profile

  Scenario: The profile columns are added once
    Given a Postgres carousel_projects table without the profile columns
    When the one-shot runs twice with --apply --verify
    Then the first run adds both nullable columns and keeps the rows
    And the second run adds nothing

  Scenario: Verify fails while a profile column is missing
    Given a Postgres carousel_projects table without the profile columns
    When the one-shot runs with --verify only
    Then the command exits 1 and names the missing columns

  Scenario: The profile columns one-shot leaves other databases alone
    Given a database that is not Postgres or has no carousel_projects table
    When the one-shot runs with --apply --verify
    Then it reports there is nothing to do and exits 0

  Scenario: The deploy adds the profile columns without keeping the stack down
    Given the deploy workflow
    Then the one-shot runs before the stack comes up
    And its failure is captured, the stack stays up, and the job fails at the end
