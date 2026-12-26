Feature: The editor and the workspace say how things are
  As a person who works on a carousel
  I want an answer soon and a state that is true
  So that I neither wait for nothing nor change what cannot change

  Scenario: The second model helps when the first is slow
    Given a writer whose first model takes too long
    When other words are asked
    Then the second model is asked as well and the first answer is given

  Scenario: The first model answers after the second was asked
    Given a second model that is even slower
    When other words are asked
    Then the answer of the first model is given and nobody waits for the second

  Scenario: A step that runs is not shown as approved
    Given an approved step whose next step is being made
    When the workspace reads the state
    Then it says that the carousel is in progress

  Scenario: The editor says that published texts stay
    Given a published carousel of a company whose texts are scored
    When its slides are opened
    Then the answer says that its texts are final
    And a personal carousel or one not published may still change

  Scenario: Later rewrites follow the writer's instruction too
    Given a studio that told its writer how to work
    When a first draft is put in the studio's voice, shortened or repaired
    Then the model reads that instruction again
    And the voice score is given without it
