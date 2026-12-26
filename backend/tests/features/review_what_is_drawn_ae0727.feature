Feature: The reviewer judges what a slide draws
  As the person who approves a company's carousels
  I want the scores to be about the words a reader sees
  So that a text that is on no slide never holds my approval

  Scenario: The reviewer gets the words of every slide as they are drawn
    Given a company's carousel with drawings, lists and labels
    When its words are read for the reviewer
    Then each of them is on the drawn slide

  Scenario: A saved text that is not drawn is left out
    Given slides with an opening strip under a text, a fifth point, numbers and labels nothing draws
    When their words are read for the reviewer
    Then none of these is among them

  Scenario: The last slide is judged by the sentence it draws
    Given a company's carousel whose last slide draws the company's own sentence
    When its words are read for the reviewer
    Then the last slide has that sentence and its labels, and not its saved copy

  Scenario: A change to a text no reader sees asks for no new scores
    Given a company's carousel whose text has its scores
    When only a text that is not drawn changes
    Then the scores still count
    And an approval is not taken back

  Scenario: A template that does not tell what it draws keeps every saved text
    Given a company with another template
    When its carousel is scored
    Then the reviewer gets every saved text, as before
