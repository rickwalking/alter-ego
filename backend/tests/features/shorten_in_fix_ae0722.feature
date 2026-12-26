Feature: The automatic fix shortens a text instead of dropping it
  As a person whose carousel is held at the review
  I want a good rewrite to be kept when only its length is wrong
  So that the automatic fix ends with a slide that passes

  Scenario: A rewrite with a heading that is too long is shortened
    Given a slide with a low voice score
    When the rewrite scores well but its heading is over the limit
    Then only the heading is shortened
    And the slide is fixed on the first attempt

  Scenario: A rewrite within its limits is not shortened
    Given a slide with a low voice score
    When the rewrite scores well and fits its limits
    Then no text is sent to be shortened

  Scenario: The next attempt knows that the last one was too long
    Given a rewrite that could not be shortened
    When the slide is written again
    Then the limit and the length of the dropped heading are in the request

  Scenario: A fix can be followed while it runs
    Given a slide that needs two attempts
    When the second attempt starts
    Then the first one is already in the log
