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

  Scenario: A count never goes back
    Given slides that end side by side
    When each one is told
    Then the counts arrive one after the other, in their order

  Scenario: A slide too close to another is named
    Given written slides that say almost the same
    When one of them is written again
    Then it is named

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
    When the step changes, waits for a review, finishes or another run starts
    Then the workflow state tells no work

  Scenario: Nobody listens outside of a run
    Given a step called outside of a run
    When it tells its work
    Then nothing happens

  Scenario: A run past its gate
    Given an approval whose run already makes the next step
    When the workflow state is read
    Then the step it names is the one being made, not the one after it

  Scenario: A page that opens during the first step
    Given a carousel whose research is being made and has no state yet
    When its live updates are opened
    Then what is being done now comes first and the updates go on

  Scenario: A carousel that starts
    Given a carousel whose research is being made
    When the workflow state still stands at the brief
    Then the step it names is the research

  Scenario: The state names the step that is made
    Given a decision taken at a step
    When its run has not left the gate yet
    Then the workflow state names the step it makes, or none when that is not known
