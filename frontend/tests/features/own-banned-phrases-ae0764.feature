Feature: The owner's own banned phrases on the page

  Scenario: Shown on the page
    Given a slide with a phrase the owner's voice bans
    When the owner looks at its checks
    Then they read the phrase, and the slide can be approved as it is
