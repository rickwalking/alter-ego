Feature: The review shows a company's slides as they are drawn
  As the person who approves a company's carousels
  I want the review to show what the slides really say
  So that what I approve is what gets published

  Scenario: The last slide shows the sentence that is drawn
    Given a company's carousel whose last slide draws the company's own sentence
    When the review cannot be edited
    Then it shows that sentence in both languages instead of the slide's stored copy

  Scenario: An editable last slide says that its fields are not drawn
    Given the same carousel in the content step
    Then the sentence is shown above the fields
    And a note says that the fields do not appear on the slide

  Scenario: A slide shows the source in its footer
    Given a slide that names a source
    Then the review shows that source under the slide's copy

  Scenario: New slides show their own source without a reload
    Given a review page that is open while the slides are written again
    When the run reaches its review
    Then the page shows the sources of the new slides

  Scenario: A law without a source is explained in the reader's language
    Given a warning about a slide that says what a law requires and names no source
    Then the review explains it in words

  Scenario: A carousel that draws only its copy is reviewed as before
    Given a carousel whose slides draw only their copy
    Then the review adds nothing to them
