Feature: Add texts and bullets anywhere on a slide

  Scenario: Add a text
    Given a slide in the editor
    When a person adds a text and writes it
    Then it is saved with a free place on the slide, and undo takes it away

  Scenario: A bullet with an icon
    Given an added bullet
    When the person chooses another icon or none
    Then the bullet is saved with it

  Scenario: Delete the last one
    Given a slide with one added text
    When the person deletes it
    Then the slide has no added texts left

  Scenario: Place on the slide
    Given an added text on the drawn slide
    When it is moved
    Then it lies there at once, and it has no original place to go back to

  Scenario: A free place
    Given a slide with texts and a drawing
    When a person adds a text
    Then it starts below the texts, or else above them, in line with the title
    And it is on no drawing or photo while there is room, nor exactly on another new text

  Scenario: No more room or no changes
    Given a slide with six added texts, or a carousel that is published
    When the person looks at the list
    Then nothing more can be added
