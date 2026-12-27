Feature: A run tells what it is doing
  As the page that shows a carousel being made
  I want each step to tell its work with the facts it knows
  So that the person who waits reads what is really happening

  Scenario: Reading a source tells its site
    Given sources from the web
    When they are read and the topic is searched
    Then the sites being read are told, then the search, then how many were kept and dropped

  Scenario: Summing up counts the sources already read
    Given three sources
    When they are summed up
    Then the first one is told as zero of three

  Scenario: Slides are counted as they are written
    Given an outline
    When its slides are written side by side
    Then the count goes from zero to all of them

  Scenario: A rewrite names its slides
    Given slides that break a rule
    When the texts are repaired
    Then the slides being rewritten are named

  Scenario: The translation is told
    Given slides in Portuguese
    When they are translated
    Then the translation is told

  Scenario: Work told in the worker reaches the page
    Given a run in the worker
    When a step tells its work
    Then the page that is open receives it
    And the page that opens later reads it from the workflow state

  Scenario: Work ends with its step
    Given work that was told
    When the step changes, waits for a review or finishes
    Then the workflow state tells no work

  Scenario: Nobody listens outside of a run
    Given a step called outside of a run
    When it tells its work
    Then nothing happens

  Scenario: The state names the step that is made
    Given a decision taken at a step
    When its run waits or works
    Then the workflow state names the step it makes, or none when that is not known
