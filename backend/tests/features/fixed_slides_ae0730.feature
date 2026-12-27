Feature: The reviewer asks only for what a person can change
  As the person who corrects a company's carousel
  I want the reviewer to know that the slides are fixed
  So that I can follow everything it asks for

  Scenario: The first review of the finished text knows the slides are fixed
    Given a finished text without a review yet
    When it is given to the reviewer
    Then the reviewer is told to ask for changes of words, never of the number or order of slides

  Scenario: A later review lets go of a comment that asked for a split
    Given an earlier review that asked to split a slide
    When the corrected text is given to the reviewer
    Then the reviewer is told the same
    And that such a comment is corrected when the slide is clear as it is now

  Scenario: The drafts are scored as before
    Given drafts whose number of slides can still change
    When they are given to the reviewer
    Then nothing is said about fixed slides
