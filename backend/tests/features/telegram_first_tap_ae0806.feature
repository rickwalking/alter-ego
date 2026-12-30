Feature: Telegram says at the first tap that a carousel cannot be approved
  As the owner who approves on Telegram
  I want to hear at once why a carousel cannot be approved
  So that I do not choose a time to post for nothing

  Scenario Outline: The first tap says why
    Given a finished carousel that waits for its review
    And <reason>
    When the owner taps "Approve" on Telegram
    Then the message says why nothing was approved
    And no time to post is offered
    And the review stays open with its buttons

    Examples:
      | reason                                          |
      | its text breaks a claim rule                    |
      | its text is under the minimum score             |
      | the slide editor holds changes                  |
      | its slides wait to be made again                |
      | the last slide needs an avatar and has none     |
      | its business profile may not publish            |

  Scenario: The schedule button of the review says why too
    Given a finished carousel whose text breaks a claim rule
    When the owner taps "Agendar" on the review
    Then the message says why nothing was approved
    And no day is offered

  Scenario: A scheduled carousel can still be moved
    Given a carousel that is approved and scheduled
    When the owner taps "Mudar dia/horário"
    Then the days are offered without another check

  Scenario: A carousel in order offers the times as before
    Given a finished carousel that can be approved
    When the owner taps "Approve" on Telegram
    Then "publish now" and "schedule" are offered
    And nothing is approved yet

  Scenario: A carousel that was already approved offers the times
    Given a carousel that was approved and whose schedule was cancelled
    When the owner taps "Approve" on Telegram
    Then "publish now" and "schedule" are offered

  Scenario: The text breaks a rule after the times were offered
    Given the times were offered
    And the caption now breaks a claim rule
    When the owner picks a time
    Then the message says why nothing was approved
    And the carousel still waits for its review and is not marked as failed

  Scenario: Asking changes nothing
    Given a finished carousel whose caption breaks a claim rule
    When Telegram asks whether it can be approved
    Then the carousel is as it was

  Scenario: An unexpected fault is not hidden
    Given the check meets a fault nobody expected
    When Telegram asks whether the carousel can be approved
    Then the fault is raised and nothing is offered
