Feature: A slow review still ends with scores
  As the person who approves a company's carousel
  I want a slow model to have time to answer
  So that a review does not end without scores

  Scenario: The review outlasts its slowest model
    Given a review that compares the slides with their sources
    When the first model uses all of its own time
    Then the review has time left for the next model

  Scenario: A review that never answers ends
    Given a review that compares the slides with their sources
    When no model answers within the limit
    Then the review ends without scores
