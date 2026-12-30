Feature: Edit the slides as they look
  The slides are changed on the drawing the final files are made from. The page saves by
  itself; the files are made only when the person finishes.

  Background:
    Given a carousel whose slides are written
    And its slides open in the editor

  Scenario: The way to the editor
    Given the page of a carousel
    When its slides are written
    Then the page offers to edit them, and not before

  Scenario: A title with marks
    Given a carousel whose title has words in bold
    Then the bar and the pictures of other carousels show the title without the marks

  Scenario: Typing on the slide
    When a text is typed over on the slide
    Then the same text shows beside it and is saved a moment later

  Scenario: Typing beside the slide
    When a text is changed in its field
    Then the slide shows it at once, with its bold words bold

  Scenario: A redraw while typing
    Given a text being typed on the slide
    When the saved slide is drawn again
    Then typing goes on at the same place

  Scenario: Undo and redo
    Given a changed text, a changed size and an approval
    When they are undone and redone, with the buttons or the keyboard
    Then each step is the same as it was

  Scenario: Leaving while a change waits
    Given a change that is not saved yet
    When the page is left
    Then the change is saved

  Scenario: A save that does not work
    Given the site cannot be reached
    When a text is changed
    Then the page says so, keeps the change and saves it when asked again

  Scenario: Leaving with a change that could not be saved
    Given a change that could not be saved
    When the person goes back to the carousel
    Then they are asked first

  Scenario: Someone else saved first
    Given two people with the same slides open
    When the second one saves
    Then the page offers the newer slides or the own changes on top
    And nothing is replaced before the person chooses

  Scenario: Approving a slide with something to fix
    Given a text that is too long
    When the slide is approved
    Then it stays open and the page says which text to fix

  Scenario: Larger and smaller
    When a text is made larger or smaller
    Then the page shows its size on the slide, within the steps there are

  Scenario: The other language
    When the other language is chosen
    Then its texts are drawn and changed

  Scenario: A text the slide does not show
    Given a text the carousel keeps and the slide does not show
    Then the list says so

  Scenario: An earlier version
    Given a draft with versions
    When one is seen and put back
    Then its slides are on the page, and that can be undone

  Scenario: Finishing a finished carousel
    Given a finished carousel with a changed slide
    When it is saved
    Then the page says the new files are ready

  Scenario: Finishing before the final approval
    Given a carousel in review
    When every slide is approved and it is finished
    Then the page of the carousel opens again

  Scenario: Finishing is refused
    Given a slide that is held or files that cannot be made
    When it is finished
    Then the page says why

  Scenario: A run is on
    Given a carousel that is being made
    Then nothing can be changed until it is done
    And then the new slides open

  Scenario: The pictures are being reviewed
    Given a carousel whose pictures wait for a person
    Then the texts can still be changed
    And each slide can be approved

  Scenario: The slides cannot be opened
    Given slides that are not written yet or cannot be read
    Then the page says so and leads back
