@AE-0691 @backend @carousels
Feature: "Mais ideias" has time to answer (AE-0691)
  The fast model needs up to half a minute for two ideas and more for six. The
  ideas come from concurrent calls of two ideas, each about its own kind of
  photo, so a slow or failed call does not lose the others.

  Scenario: Three concurrent calls give six ideas
    Given each call answers two ideas
    When the owner asks for cover prompt ideas
    Then three calls run at the same time
    And their six ideas are returned in the order of the calls

  Scenario: Each call is asked for its own kind of photo
    When the prompts of the three calls are rendered
    Then each asks for two ideas
    And each names other places, light, framing and clothes

  Scenario: A failed call keeps the ideas of the others
    Given one call fails and two calls answer two ideas each
    When the owner asks for cover prompt ideas
    Then the four ideas are returned without a second round

  Scenario: A late call is not waited for once there are enough ideas
    Given two calls answered and the third is still running
    When the waiting time for all ideas is over
    Then the ideas so far are returned and the late call is cancelled

  Scenario: Too few ideas before the waiting time is over
    Given only one call has answered when the waiting time is over
    When a second call answers later
    Then the ideas of both are returned

  Scenario: The calls without ideas are asked once more
    Given one call answers two ideas and the others fail
    When the owner asks for cover prompt ideas
    Then only the failed calls are asked again
    And the ideas of both rounds are returned

  Scenario: Repeats between calls are dropped
    Given two calls give the same place and pose, or the same text
    When the ideas are merged
    Then the repeated idea is kept once

  Scenario: The whole request is bounded
    Given no call answers
    When the owner asks for cover prompt ideas
    Then the request ends within its total time and the API answers 503
    And that time is below the 100 seconds of the edge proxy

  Scenario: The scene of an automatic cover stays
    When an automatic cover's scene is written
    Then it is one call at a time for two ideas with 60 seconds each

  Scenario: A cancelled probe does not block the model
    Given the model's circuit breaker lets one probe call through
    When that call is cancelled
    Then the next call may probe the model
