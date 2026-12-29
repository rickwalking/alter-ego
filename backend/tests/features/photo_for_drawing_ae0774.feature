Feature: A photo in the place of the drawing on a company's slides
  A company's template draws an object on most slides. A person can put a photo there,
  shown as a paper print, and take the drawing back.

  Scenario: A photo takes the place of the drawing
    Given a company's slide with a drawn object
    When a person chooses a photo for it
    Then the slide shows the photo as a paper print, and no drawing nor its labels
    And every other slide stays as it was

  Scenario: The drawing comes back
    Given a company's slide with a photo
    When the photo is taken away
    Then the slide is drawn exactly as before

  Scenario: A photo of others names its author
    Given a photo with a credit
    When the slide is drawn in Portuguese or in English
    Then the author and the licence are on the lower edge of the print

  Scenario: A very long name of an author
    Given a credit that does not fit in the smallest size
    When the slide is exported
    Then all of it is there, drawn narrower

  Scenario: The photo is placed and filtered
    Given a company's slide with a photo
    When a person changes its zoom, position, light or filter
    Then only the photo changes, and the files are made

  Scenario: The template itself may not blur or shade
    Given a company's slide with a photo
    When something outside the photo is blurred
    Then the export is refused as before

  Scenario: A slide without a drawing has no place for a photo
    Given a company's list, checklist or last slide
    When its look names a photo
    Then the slide is drawn without it

  Scenario: The first photo of a company's carousel
    Given a company's carousel that has no folder of pictures
    When a person sends a photo
    Then it is kept for the carousel

  Scenario: A carousel whose pictures are not made yet
    Given a carousel with generated pictures that has none yet
    When a person sends a photo
    Then it is refused as before
