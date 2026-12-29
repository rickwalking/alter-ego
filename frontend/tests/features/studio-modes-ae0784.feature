Feature: Each studio offers the modes that make sense for it (AE-0784)
  Scenario: The personal studio offers every mode
    Given the create form of the personal studio
    Then it offers the news, the two point of view modes, educational, story and curiosities
    And each mode says what it needs

  Scenario: An added mode is sent with the persona and the style
    Given the create form with "Story", a persona, a theme and an image preset
    When the owner starts the carousel
    Then the request carries the mode, the persona, the theme and the image style
    And it has no point of view field

  Scenario: A company offers curiosities
    Given the create form of a company whose profile offers curiosities
    Then the format can be chosen and is sent

  Scenario: A company's voice and look are fixed, and the form says so
    Given the create form of a company
    Then it says that the persona and the style are the ones of its profile

  Scenario: A mode that cites sources is started without any
    Given a carousel whose mode names the source of each claim
    When it is started without a source
    Then the page asks for a source in the reader's language

  Scenario: The source in the list of texts
    Given a slide that names its source
    When a person writes the name another way
    Then it is saved like the other texts

  Scenario: A source without a name
    Given a source whose name was removed
    When the slide is checked
    Then the page says so in its own words
