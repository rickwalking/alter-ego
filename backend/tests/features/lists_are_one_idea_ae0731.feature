Feature: A slide that lists points is one idea
  As the person who corrects a company's carousel
  I want the reviewer to know which slides are lists
  So that a list is not called too many ideas

  Scenario: The reviewer is told which slides are lists
    Given a company's carousel with slides that list points and slides that do not
    When its final text is given to the reviewer
    Then each slide that lists points says so, with their number
    And no other slide does

  Scenario: The number of points is no fault
    Given a finished text
    When it is given to the reviewer
    Then the reviewer is told that a list is one idea and to quote the words to cut

  Scenario: A later review lets go of a comment about too many points
    Given an earlier review that said a list has more than one idea
    When the text is given to the reviewer again
    Then the reviewer is told to let go of that comment

  Scenario: Marking a list does not make a slide a changed one
    Given a list slide that was reviewed before lists were marked
    When its words are the same
    Then it counts as not changed
