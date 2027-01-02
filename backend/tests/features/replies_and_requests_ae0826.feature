Feature: An agent's whole answer, and a request that is met or answered
  As a person who works with the team of the studio
  I want to read all they say and to know what was not done
  So that I do not find it out after the post is public

  Scenario: A long answer is kept whole
    Given an agent whose answer has more than 600 characters
    When the answer is stored
    Then every word of it is there

  Scenario: An answer beyond the limit ends after a whole word
    Given an agent whose answer is longer than the limit
    When the answer is stored
    Then it ends after a whole word with an ellipsis

  Scenario: A change of one text comes in both languages
    Given a text that exists in Portuguese and in English
    When other words are asked for in one of them
    Then the suggestion has the same change for the other one

  Scenario: The other language is offered only when it passes the checks
    Given a writer whose text in the other language does not pass the checks
    When no better one is found
    Then the words that were asked for are offered alone

  Scenario: A request about one language leaves the other alone
    Given a writer who gives no text for the other language
    When other words are asked for
    Then the suggestion is for the one language only

  Scenario: Published texts do not change through the other language
    Given a public carousel whose Portuguese texts are final
    When other words are asked for in English
    Then no Portuguese text is suggested

  Scenario: A named slide that did not change is told
    Given a correction that names several slides
    When the writer changes only some of them
    Then the answer names the slides that stayed as they were
    And the answer counts as partly done

  Scenario: The writer is asked once about a slide it left out
    Given a correction that names several slides
    When the writer's answer leaves one out without saying so
    Then the writer is asked about that slide once
    And its second answer is taken as it is

  Scenario: The planner names the slides that stayed
    Given a request about two slides of the plan
    When the planner changes one of them
    Then the answer names the other one

  Scenario: The texts are changed while the pictures are reviewed
    Given a carousel whose pictures are ready
    When a person asks for a change of the texts
    Then only the texts are written again
    And the changes made in the editor are kept
    And the request is not read as a wish for other pictures

  Scenario: The pictures go back to the texts only
    Given a carousel whose pictures are ready
    When it is sent back to its research
    Then the request is refused

  Scenario: A number that no slide has is told
    Given a carousel of eight slides
    When a request names slide 99
    Then the answer says that there is no slide 99
    And it says so too when nothing changed
    And the writer is told not to change another slide instead

  Scenario: A slide to be left as it is counts as no failure
    Given a request that says "slide 2: leave it as it is"
    When the other parts of the request are done
    Then slide 2 is as it was
    And the answer does not name slide 2 as one that did not change

  Scenario: A point that is taken out of a list that needs it
    Given a summary with the three points it needs
    When a person asks the writer to take one out
    Then another point that the texts and sources support takes its place
    And no two points say the same
    And the answer says that the slide needs three points

  Scenario: Nothing supports another point
    Given a summary with the three points it needs
    When nothing in the texts and sources supports another point
    Then the list stays as it is
    And the answer says that the slide needs that number of points
