Feature: Odd requests and busy workers get the right answer
  As the operator of the studio
  I want bad input refused plainly and the worker to keep enough connections
  So that nothing fails for a reason nobody can see

  Scenario: Text that cannot be stored is refused
    Given a request with half an emoji or a null character in its text
    When it reaches the API
    Then the answer is 422 with the code "text_not_storable"

  Scenario: Whole emoji and odd but storable text pass unchanged
    Given a request with escaped emoji, or text that only names an escape
    When it reaches the API
    Then the body arrives as it was sent

  Scenario: The bots' API cleans its own text
    Given a request to the autopilot's API with a null character in its text
    When it reaches the API
    Then the route gets it as sent and takes the character out as before

  Scenario: Another company's carousel answers like an unknown id
    Given a user of one company
    When the user asks about a carousel of another company and about an unknown id
    Then both answers are the same

  Scenario: The worker keeps connections for the work beside the carousels
    Given a worker that makes one carousel at a time
    Then its pool has a share for the autopilot's checks, the heartbeat and the sweeps
    And that share does not grow with the number of carousels
