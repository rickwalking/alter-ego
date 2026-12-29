Feature: A persona signs its own carousels

  Scenario: The persona page keeps how a persona signs
    Given a persona without a public identity
    When a person writes its name, handle and closing sentence
    Then the saved persona has them

  Scenario: A photo is kept square, and one that cannot be read is refused
    Given the form of a persona
    When a person chooses a photo
    Then it is shown and can be taken away
    And a file that is no photo is refused with a reason

  Scenario: A handle nobody can have is refused
    When a person writes a handle with a space
    Then the form is not saved and says what to correct

  Scenario: The last slide can be signed otherwise in one carousel
    Given the last slide of a carousel
    When a person writes another name
    Then it is saved with that slide, and one click brings the persona's back

  Scenario: Only the last slide has a signature
    Given a slide in the middle
    Then no signature is offered

  Scenario: A part can be left out
    When a person empties the handle and removes the photo
    Then the slide is saved without them

  Scenario: The signature takes a photo of the carousel, never one that needs a credit
    When a person chooses a photo for the signature
    Then the library of photos of others is not offered
    And the chosen one is saved

  Scenario: A text the studio corrects arrives while the person goes on
    Given a save that is on its way
    When the person changes another part of the slide before the answer
    Then the corrected text is taken and the person's change stays
