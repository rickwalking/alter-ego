Feature: Etiqueta template
  A company profile can select a template that draws objects with handwritten labels.

  Scenario: Render the reference deck
    Given the approved insurance copy
    When the official renderer draws it in PT and EN
    Then every slide has its object, copy, citation and counter

  Scenario: Export the reference deck
    Given the approved insurance copy
    When the official exporter runs in both sizes
    Then every slide is 1080 by 1350, or 2160 by 2700 in HD

  Scenario: Long name on a label
    Given a label text of the maximum length, with accents
    When the slide is rendered
    Then the text fits inside the label

  Scenario: Label text over the limit
    Given a label text longer than its object allows
    When the slide's object is read
    Then that label and the ones after it stay blank

  Scenario: Unknown object
    Given a slide whose object key is not in the library
    When it is rendered
    Then the role's fallback object is used and a warning is recorded

  Scenario: Longest copy
    Given a heading and a body at the contract's limits
    When the slide is rendered
    Then the object shrinks and the copy stays clear of the footer

  Scenario: Neighboring slides differ
    Given a deck of eight slides
    When it is rendered
    Then no two slides in a row share a ground
    And no composition appears three times in a row

  Scenario: A list with near-limit points
    Given a list slide with a paragraph and up to four long points
    When it is rendered and exported
    Then every point stays inside its own row
    And all points of a list have the same size

  Scenario: No copy is dropped
    Given slides with a paragraph and points in any combination
    When they are rendered
    Then every text appears on its slide
    And an opening strip takes the place of a missing paragraph

  Scenario: A character the handwriting cannot draw
    Given a label with an emoji
    When the slide's object is read
    Then that label stays blank and the export goes on

  Scenario: The page is damaged after it was drawn
    Given a page whose footer, copy, drawing or label was moved out of place
    When it is exported
    Then the export fails and names the slide

  Scenario: A design change is asked for
    Given a carousel on this template
    When the owner asks for a CSS change
    Then it is refused before any model call

  Scenario: A font does not load
    Given a page whose font is broken
    When it is exported
    Then the export fails with a typed error

  Scenario: Contrast
    Given the profile's colors
    When text sits on each ground
    Then the contrast is at least 4.5 to 1

  Scenario: Text from the model is not markup
    Given a label and a heading with HTML in them
    When the slide is rendered
    Then the HTML is shown as text

  Scenario: The object survives the pipeline
    Given an outline that chose an object
    When the slide is drafted, stored, translated and rendered
    Then both languages show that object

  Scenario: Objects are asked for only when the template draws them
    Given profiles on each template
    When the outline prompt is rendered
    Then only the etiqueta profile's prompt lists the objects

  Scenario: No generated images
    Given a news carousel on this template
    When the images are planned
    Then none is asked for

  Scenario: A color is missing
    Given a profile on this template without one of its colors
    When the profile is validated
    Then it is refused and the color is named

  Scenario: The last slide names nobody
    Given a deck that asks to be sent and whose copy names nobody
    When it is rendered
    Then the last label says who to send it to, not the company's name
