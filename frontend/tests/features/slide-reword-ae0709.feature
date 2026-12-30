Feature: Ask the writer for other words
  Beside the open text of a slide, whoever writes for the studio can be asked to change
  it. The suggestion is shown next to the words there are. Using it is an ordinary edit.

  Background:
    Given the slides of a carousel open in the editor
    And a text of a slide open

  Scenario: Words selected on the slide
    Given words selected on the slide itself
    When other words are asked and used
    Then only those words change and the change can be undone

  Scenario: Words selected beside the slide
    Given a part of a word selected in the field beside the slide
    When the box is looked at
    Then it names the whole word, and the whole text can be chosen again

  Scenario: Nothing changes until it is accepted
    Given a suggestion on screen
    When the person keeps their own words
    Then nothing was saved and the slide is as before

  Scenario: Try again
    Given a suggestion for what the person wrote
    When they try again
    Then what they wrote is still there to be changed

  Scenario: The writer's own name
    Given a studio that renamed its writer
    When a text is opened
    Then the box shows the new name

  Scenario: What was typed is saved first
    Given a text typed a moment ago
    When other words are asked
    Then they are asked about the text as typed

  Scenario: The text changed meanwhile
    Given a suggestion on screen
    When the text is typed over
    Then the suggestion is gone and the person is told

  Scenario: No suggestion
    Given a writer who finds nothing, cannot be reached or was asked too often
    When other words are asked
    Then the page says why and the text stays

  Scenario: Nothing to ask on a locked slide
    Given slides a run is writing or an empty text
    When it is opened
    Then the writer is not offered

  Scenario: The carousel moved on since the page last read it
    Given slides read before the carousel was finished
    When the editor is opened again and other words are asked
    Then they are asked about the slides there are now

  Scenario: The files are still being made
    Given slides read before the last step began
    When the editor is opened while they cannot be edited
    Then the page says so and opens them by itself once they can
