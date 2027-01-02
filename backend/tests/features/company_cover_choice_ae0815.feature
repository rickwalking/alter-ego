Feature: A company chooses the cover of one carousel

  The first slide of a company shows what its design makes. For one carousel a person can
  choose a photo instead: one they send, of a person, or one of the free libraries. They
  say first that they answer for its use. Without a choice every carousel stays as it is.

  Scenario: A photo of a person
    Given a person of a company says that they answer for a photo
    When they send it and create a carousel with it
    Then the carousel keeps a copy of its own

  Scenario: A photo of the free libraries
    Given a person of a company says that they answer for a photo
    When they take one that was found and create a carousel with it
    Then the carousel keeps a copy with its author and licence

  Scenario: Nobody answers for the photo
    When a photo is sent or taken and nobody says that they answer for it
    Then it is refused with a code and nothing is kept

  Scenario: A file that is no picture
    When something else is sent
    Then it is refused and nothing is kept

  Scenario: A company without a choice
    When a person of a company creates a carousel and says nothing about the cover
    Then what is stored is what was stored before there was a choice

  Scenario: The personal studio has no such choice
    When somebody asks for a cover this way in the personal studio
    Then it is refused with a code and nothing is stored

  Scenario: The photo of another company
    Given a company keeps a photo for a cover
    When a person of another company creates a carousel with its name
    Then it is refused like a photo that does not exist, and nothing is stored

  Scenario: A photo that is no longer kept
    Given a photo was kept more than a day ago and no carousel took it
    When another photo is kept
    Then the old one is gone with its credit
    And a carousel that asks for it is refused with a code

  Scenario: The first slide shows the photo
    Given a company's carousel with a chosen cover
    When its texts are written
    Then the first slide shows the photo and names its author
    And no other slide changes

  Scenario: The texts are written again
    Given the first slide shows the chosen photo
    When its texts are written again
    Then it still shows the photo

  Scenario: The person changes the cover in the editor
    Given a person took the photo off the first slide or chose another one
    When the texts are written again
    Then the chosen cover does not come back

  Scenario: No picture is made for the cover
    Given a company's carousel with generated pictures and a chosen cover
    Then no picture is made for the first slide
    And the progress counts just the others
    But when the photo was taken off, the first slide gets one like the others

  Scenario: Every design shows the photo
    Given a company's carousel in any of the designs, with a chosen cover
    When its files are made
    Then the first slide shows the photo with its author

  Scenario: The final review
    Given a company's carousel with generated pictures and a chosen cover
    Then nothing is reported as missing while the photo is there
    But the first slide is named when its file is gone

  Scenario: No picture lies under a chosen cover
    Given a carousel with generated pictures and a chosen cover
    When its slides are drawn for the editor
    Then the first slide is named as one without a picture of its own, also while the photo is on it
    And a slide whose picture was made is not
