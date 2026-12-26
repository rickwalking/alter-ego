Feature: The worker runs two carousels at once
  A long automatic carousel does not make a company wait until it ends, and one
  company never takes both places.

  Scenario: Two companies run at the same time
    Given the worker has two places and a job of the owner's studio runs
    When a job of another company is next
    Then both run at the same time

  Scenario: One company never takes both places
    Given the worker has two places and a job of a company runs
    When another job of the same company is next
    Then it is put back untouched
    And the job of another company behind it runs

  Scenario: Automatic work never takes both places
    Given the worker has two places and an automatic carousel runs
    When an automatic carousel of another company is next
    Then it is put back untouched

  Scenario: A job that was put back runs as soon as a place is free
    Given a job was put back because its company had one running
    When that one ends
    Then the job that was put back is due at once

  Scenario: Work goes on when the jobs cannot be woken
    Given waking the jobs that were put back fails
    When a job ends
    Then the failure is logged and the jobs come back by themselves

  Scenario: One place works as before
    Given the worker has one place
    When a job is picked
    Then it runs without any check

  Scenario: Two carousels do not run out of database connections
    Given one carousel uses most of the worker's connections
    When the worker has two places
    Then it has twice as many connections
