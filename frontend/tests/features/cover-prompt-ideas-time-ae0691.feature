@AE-0691 @frontend @dashboard
Feature: "Mais ideias" shows that it is working (AE-0691)

  Scenario: The form says that ideas are being written
    Given a topic of at least three characters
    When the owner presses "Mais ideias"
    Then a status says that the AI is writing ideas and how long it may take
    And the suggestions on screen stay usable
    And the status goes away when the ideas arrive

  Scenario: A failed request can be tried again
    Given the ideas request failed
    When the owner presses "Tentar de novo"
    Then the request is sent again and the error goes away
    And the new ideas are shown

  Scenario: The Next.js proxy waits longer than the backend
    Given the dashboard is served without nginx
    When the backend takes its full time for the ideas
    Then the proxy does not cut the request
