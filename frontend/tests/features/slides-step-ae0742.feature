Feature: Texts and pictures are one step, done in the editor
  As the person who makes a carousel
  I want to see the slides while they are written, drawn and approved
  So that I fix them where they are and approve once

  Scenario: Texts and pictures are one step
    Given a carousel whose texts wait, whose design is made or whose pictures are drawn
    Then the page is at the step "Slides", the fourth of six
    And the step names the writer and the designer

  Scenario: A link to one of the two earlier steps opens the slides
    Given a saved link to the step "content" or "images"
    When a person opens it
    Then the step "Slides" opens

  Scenario: The first texts are being written
    Given a carousel whose slides are not written yet
    Then the step says who writes them
    And the editor opens by itself once they are written

  Scenario: The designer draws while a person edits
    Given texts that are written and pictures on the way
    Then the designer says which slides they are drawing and how many pictures are ready
    And the list marks each slide as being drawn or waiting
    And a slide without its picture cannot be approved
    And its texts can be changed

  Scenario: Every picture is ready
    Given the last picture was drawn
    Then the designer says how many pictures are ready
    And each slide can be approved

  Scenario: The page looks again when the pictures get further
    Given the editor is open in the page of the carousel
    When the pictures start, or are all there
    Then the page reads the carousel again

  Scenario: The pictures wait for a person
    Given a check that holds the pictures
    Then the page says why, and the person can have them made
    And a refusal says what to do

  Scenario: Finishing goes on with the carousel in the same page
    Given every slide is approved with its picture
    When the person finishes
    Then the page moves on by itself, without leaving the carousel

  Scenario: Another version of all texts
    Given the texts wait for a person
    When the person says what should change
    Then the texts are written again
    And the page said that changes made by hand are replaced

  Scenario: Another version of all pictures
    Given the pictures wait for a person
    When the person says what should change
    Then the pictures are made again

  Scenario: Another version of the texts while the design check holds the pictures
    Given a carousel that waits at the design check
    When the person says what should change
    Then the carousel goes back to the texts

  Scenario: The slides stay open to look at after the step
    Given a carousel at its final review
    When a person opens the step "Slides"
    Then the editor opens without asking for another version

  Scenario: The board says who works on a carousel
    Given a carousel whose pictures are being drawn
    When a person looks at the board
    Then its card shows the portrait and the name of the designer
    And a carousel that nobody works on names no one

  Scenario: A phone shows the step that is open
    Given a list of steps wider than the screen
    When a later step is open
    Then the list has moved to it

  Scenario: The slides with a low voice score are named
    Given pictures that a voice score holds
    When the step opens
    Then it names each slide under the minimum with its score
