Feature: Each company has its own line for generation
  One company's carousels never hold up another company, a person at the screen goes
  before automatic work, and the screen says when a carousel is waiting.

  Scenario: Companies take turns
    Given the owner's studio has three carousels waiting
    And another company has two carousels waiting
    When the next jobs are chosen
    Then the companies alternate, starting with the one served longest ago

  Scenario: A new carousel does not wait behind another company's line
    Given a company has five carousels waiting and one running
    When another company adds a carousel
    Then the new carousel is the next one to run

  Scenario: A person's approval goes before automatic carousels of the same company
    Given the owner's studio has two automatic carousels waiting
    When a person approves a step of a third carousel
    Then that step runs before both

  Scenario: Owner recovery stays first in its company
    Given an owner recovery and an approved step are waiting
    When the next jobs are chosen
    Then the recovery runs first

  Scenario: One company alone keeps the arrival order
    Given only the owner's studio has automatic carousels waiting
    When the next jobs are chosen
    Then they run in arrival order

  Scenario: A job waiting for a retry does not use up its company's turn
    Given a company's oldest job may only run again in ten minutes
    When the next jobs are chosen
    Then the company's next ready job takes the turn
    And the worker does not start the waiting job before its time

  Scenario: The worker follows the line
    Given jobs of two companies are in the real queue
    When the line is worked out
    Then the queue hands out the jobs in that order

  Scenario: Work that arrives together is handed over in turn
    Given the worker is idle
    And the owner's studio and another company add work at the same moment
    When the work is handed to the queue
    Then the first job is the one whose turn it is

  Scenario: Generation goes on when the line cannot be worked out
    Given reading the line fails
    When the dispatcher runs
    Then the jobs are still handed over and the failure is logged

  Scenario: The screen says how many are ahead
    Given a carousel waits behind a running one and another in line
    When its page asks for the workflow state
    Then the state says it is waiting with two ahead
    And it names no other company or topic

  Scenario: The clock starts with the work
    Given a carousel waited before its step started
    When its page asks for the workflow state while the step runs
    Then the start time is when the work started
