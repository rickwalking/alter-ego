Feature: A company reviews its slides as they are drawn
  As the person who approves a company's carousels
  I want the review to say what the slides really show
  So that what I approve is what gets published

  Scenario: The review shows the sentence of the last slide
    Given a company's carousel whose last slide draws the company's own sentence
    When the review is opened
    Then it has that sentence in Portuguese and in English

  Scenario: The review shows the source a slide names
    Given a company's carousel with a slide of several points that names a source
    When the review is opened
    Then it has the source of that slide
    And the drawn slide shows the source in its footer

  Scenario: Slides with points are asked for their source
    Given the outline prompt of a company
    Then it asks every slide that says what a law says for a source, the ones with points too

  Scenario: A law without a source is pointed out
    Given a carousel with claim rules and a slide that says what the law says
    When the slide names no source
    Then the content step warns about that slide
    And the warning does not hold the approval

  Scenario: A slide that names its source has no warning
    Given a carousel with claim rules and a slide that says what the law says
    When the slide names its source, or says nothing of the law
    Then the content step has no such warning

  Scenario: A personal carousel is reviewed as before
    Given a personal carousel
    When the review is opened
    Then nothing is added to it
