Feature: Small faults of the studio (AE-0785)

  Scenario: A Portuguese screen has no English menu words
    Given the studio in Portuguese
    Then the menu, the page titles and the steps have no "Workflow", "Analytics", "Dashboard", "Outline" or "Score"

  Scenario: What is typed while a request is sent stays
    Given a revision request that is being sent
    When the owner writes the next request in the same box
    Then the box still has it once the first one is done

  Scenario: A request that failed can be sent again
    Given a revision request that the server refuses
    Then the text stays in the box

  Scenario: Nothing is asked for while the start runs
    Given a carousel whose start is being asked for
    When the page would read the state
    Then no request is made, because the server has none yet

  Scenario: A failed start reads the state again
    Given a start that the server refuses
    Then the state is read once more and the reason is shown

  Scenario: The themes cannot be read
    Given the create form and a server that does not answer the palettes
    Then the form says so beside the theme and offers to try again

  Scenario: The search in the conversations fails
    Given a search the server cannot answer
    Then the sidebar says that the search failed and offers to try again
    And it does not say that there is no conversation

  Scenario: Removing a color with the thumb
    Given the slide editor on a phone
    Then the control that removes a color is at least 44 pixels wide
