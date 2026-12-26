Feature: A company reads its slides without gaps or codes
  As the person who approves a company's carousels
  I want to read every word of a slide, and problems in plain words
  So that I can decide without knowing how the tool works

  Scenario: A slide shows the handwritten labels of its drawing
    Given a slide whose drawing has handwritten labels
    Then the review lists them in both languages under the slide's copy

  Scenario: A drawing without labels adds nothing
    Given a slide whose drawing has no labels
    Then the review does not mention labels

  Scenario: A company reads problems without their code
    Given a problem on a slide of a company's carousel
    Then the content review and the design recovery explain it without its code

  Scenario: The personal studio keeps the code
    Given the same problem in the personal studio
    Then its code is shown beside the explanation

  Scenario: The top bar of a company hides what scrolls under it
    Given a company's dashboard
    Then its top bar has a solid background
    And the personal top bar keeps its see-through background
