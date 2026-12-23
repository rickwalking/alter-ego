Feature: The outline a reviewer approves is the outline the carousel uses (AE-0678)
  LangGraph replays the interrupted outline step on every resume. The outline the
  reviewer saw is saved when the graph pauses, so the replay reuses it instead of
  planning the deck again.

  Background:
    Given a carousel workflow waiting at the outline review
    And the planning model writes a different outline on every call

  Scenario: Approving keeps the outline the reviewer saw
    When the reviewer approves the outline
    Then the planning model was called once
    And the workflow holds the outline the reviewer saw

  Scenario: Requesting changes plans a new outline
    When the reviewer requests changes to the outline
    Then the reviewer sees a second outline
    And approving it keeps the second outline

  Scenario: Requesting changes twice plans a third outline
    When the reviewer requests changes to the outline twice
    Then the reviewer sees a third outline

  Scenario: The opening picked during the review reaches slide 1
    Given the owner picked another opening during the outline review
    When the reviewer approves the outline
    Then slide 1 carries the picked opening
    And the other slides are the ones the reviewer saw

  Scenario: A failed plan leaves no outline to approve
    Given the planning model fails after a change request
    When the workflow is retried
    Then the reviewer sees a new outline

  Scenario: An approval sent after a failed plan does not pass the review
    Given the planning model fails after a change request
    When an approval is sent
    Then the reviewer sees a new outline waiting for approval

  Scenario: An outline planned again after an earlier approval waits for approval
    Given the outline was approved before and is planned again
    When it is saved for the review
    Then its approval is pending
