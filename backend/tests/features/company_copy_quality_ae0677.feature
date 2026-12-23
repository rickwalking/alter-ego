Feature: Copy quality of a company's carousel

  The first carousels written by the real models had points cut in the middle of a
  sentence, a rule without its condition and a promise nobody refused.

  Scenario: The points the model wrote are the points of the slide
    Given a company's slide that lists three points
    When the model answers with three whole points
    Then the slide shows them, and none is cut out of the outline

  Scenario: An answer without enough points
    Given a company's slide that lists three points
    When the model answers with fewer than three complete ones
    Then the slide takes its points from the outline

  Scenario: The personal carousels are written as before
    Given a slide of the personal profile
    When the model answers with points
    Then the draft leaves them out, as today

  Scenario: The writer reads the article the slide cites
    Given a rule slide that cites an article of a shipped source
    When its text is written
    Then the prompt shows that article, with every condition

  Scenario: The caption ends with the profile's own sentence
    Given a carousel of the insurance profile
    When its caption is written
    Then the prompt asks for the sentence of the profile, word for word

  Scenario: The caption is written from the texts of the slides
    Given a company's carousel with a rule slide and a slide that lists points
    When its caption is written
    Then the prompt shows the text of the slide and its points, not only the titles

  Scenario: The caption of a personal carousel is asked for as before
    Given a carousel of the personal profile
    When its caption is written
    Then the prompt shows the titles only, as today

  Scenario: A shipped source needs no summary
    Given a source shipped with the profile and one the user gave
    When the research runs
    Then only the user's source is sent to a model

  Scenario: A promise to pay the amount is refused
    Given a slide that says something guarantees the amount
    When its claims are checked
    Then it is refused in both languages
