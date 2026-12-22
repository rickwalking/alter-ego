Feature: Life insurance claims
  No insurance deck is approved with a promise or a rule its sources do not support.

  Scenario: Guaranteed payment
    Given a slide that says every claim is paid
    When the claims are checked
    Then the rule is named with the words that broke it

  Scenario: Sales talk
    Given a slide with a price, urgency, a comparison, tax advice or a forbidden phrase
    When the claims are checked
    Then each one is named

  Scenario: Invented testimonial
    Given a slide that quotes a client or tells a customer's story
    When the claims are checked
    Then the testimonial is named

  Scenario: Wrong article
    Given a slide that cites an article or a law absent from its stored source
    When the claims are checked
    Then the missing article is named

  Scenario: A figure without a source
    Given a slide with a percentage its source does not hold
    When the claims are checked
    Then the figure is named

  Scenario: The reference deck
    Given the approved insurance copy and the law it cites
    When the claims are checked in both languages
    Then nothing is found
