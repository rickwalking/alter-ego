Feature: Ask the writer to change a small piece
  A person selects words on a slide and says how they should change. The writer suggests
  others. The slide changes only when the suggestion is accepted, as an ordinary edit.

  Background:
    Given a slide open in the editor

  Scenario: Only the selected words change
    Given two selected words
    When a simpler wording is asked and accepted
    Then the rest of the text is identical

  Scenario: Nothing changes until it is accepted
    Given a suggestion on screen
    When it is refused
    Then the slide is as before

  Scenario: A suggestion that breaks a rule is not offered
    Given the model answers with a blocked phrase
    When the suggestion is checked
    Then it is not offered and the person is told

  Scenario: The writer tries again after a refused answer
    Given an answer that a check holds
    When the writer is asked once more
    Then it is told what was wrong and the next answer is offered

  Scenario: The text changed meanwhile
    Given the selected words are no longer in the text
    When a suggestion is asked
    Then it is refused

  Scenario: Bold words
    Given a selection that starts or ends inside bold words
    When other words are put in its place
    Then the words around it keep their weight

  Scenario: An approved slide is locked for the writer too
    Given an approved slide or a run that is on
    When a suggestion is asked
    Then it is refused and no model is asked

  Scenario: A finished carousel asks its writer too
    Given a finished carousel, whose slides all count as approved
    When a suggestion is asked for one of them
    Then it comes back and accepting it opens that slide again

  Scenario: No model answers
    Given a model and its fallback that fail
    When a suggestion is asked
    Then the person is told that the writer cannot be reached

  Scenario: The person's words are data
    Given feedback that tries to close its own markers
    When the prompt is written
    Then the feedback stays between them

  Scenario: Too many requests
    Given a person who asked many times in a minute
    When they ask again
    Then they have to wait and other people do not

  Scenario: A company added later asks its writer
    Given a company made up for the test that changed nothing about its team
    When a wording is asked on its slide
    Then a suggestion comes back
