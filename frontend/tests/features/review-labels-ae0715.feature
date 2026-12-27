Feature: A company reads its slides without gaps or codes
  As the person who approves a company's carousels
  I want to read every word of a slide, and problems in plain words
  So that I can decide without knowing how the tool works

  Scenario: The top bar of a company hides what scrolls under it
    Given a company's dashboard
    Then its top bar has a solid background
    And the personal top bar keeps its see-through background
