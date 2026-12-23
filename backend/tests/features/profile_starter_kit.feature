Feature: Life insurance profile data
  A company deployment starts with a voice, a rubric and topics that its own people approved.

  Scenario: Seed twice
    Given the persona and rubric were already seeded
    When the seed runs again
    Then nothing changes

  Scenario: The personal persona is safe
    Given the persona named Pedro exists
    When the insurance seed runs
    Then the Pedro persona is unchanged

  Scenario: An edit made in the studio survives
    Given someone edited the seeded persona
    When the seed runs again
    Then the edit is kept and the report says it differs

  Scenario: Topic without a source
    Given a starting topic with no stored passage
    When the seed validates
    Then it fails and names the topic

  Scenario: Approved text changes
    Given the company approved the text
    When one sample changes
    Then the approval is outdated

  Scenario: Publishing without approval
    Given a profile with claim rules that wants to publish
    When its text has no current approval
    Then the backend refuses to start

  Scenario: A company carousel without a chosen persona
    Given the insurance persona was seeded
    When a carousel is created without a persona
    Then it is stored with the insurance persona

  Scenario: A personal carousel without a chosen persona
    Given the personal deployment
    When a carousel is created without a persona
    Then it is stored without one
