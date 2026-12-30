Feature: A phrase of the author left in Portuguese, on the page

  Scenario: Shown in both languages of the page
    Given a slide whose English text keeps a Portuguese phrase of the voice
    When the owner looks at its checks
    Then they read what is wrong and the phrase itself
