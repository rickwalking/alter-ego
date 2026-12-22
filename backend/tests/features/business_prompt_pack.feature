Feature: Business prompt pack
  A carousel that a company signs is written by prompts that name no sector and no person.

  Scenario: The pack is not tied to insurance
    Given a fictional retail profile on the business pack
    When its prompts are rendered in every role
    Then they contain no insurance, technology or personal terms

  Scenario: The profile speaks in every writing prompt
    Given a profile with a name and forbidden phrases
    When a writing prompt of the pack is rendered
    Then the name and the phrases are in it

  Scenario: The instructions follow the pack
    Given an outline or slide request of each pack
    When its instructions are built
    Then the business ones hold no instruction written for the personal profile
    And the personal ones are the ones used before

  Scenario: A rule asks for its source
    Given the educational and the news contracts
    When their outline prompts are rendered
    Then only the educational one asks for a citation
