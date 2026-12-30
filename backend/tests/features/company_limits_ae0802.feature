Feature: What each company may use (AE-0802)

  Background:
    Given a company created in the studio

  Scenario: The owner sees what each company used
    Given the company created a carousel and asked the team for a change
    When the owner opens the companies
    Then today's numbers, the limits, the people and the open invitations are there

  Scenario: Limits per day and per month
    Given the owner set the limits of the company
    When its people reach one of them
    Then the next one is refused with the limit that was reached

  Scenario: All companies together
    Given a ceiling for every company together
    When one company uses it up
    Then another company is refused, and its own numbers do not change

  Scenario: Changed limits count at once
    Given a company that has nothing left today
    When the owner raises the limit
    Then the next request is accepted

  Scenario: A paused company
    When the owner pauses the company
    Then its people are refused, nothing is deleted and the owner still opens it
    And it works again after the pause

  Scenario: The most people
    Given a company with all the people it may have
    When the owner adds one more
    Then it is refused

  Scenario: The autopilot is not allowed
    Given a company the owner did not allow the autopilot
    When its people turn it on for a carousel or for new ones
    Then it is refused, and turning it off still works

  Scenario: Pictures count as pictures and as requests
    When a person asks for a picture
    Then one picture and one request are counted, or none when one is used up

  Scenario: The owner is never counted
    When the owner works in the company or in their own studio
    Then no number changes

  Scenario: Limits that make no sense
    When the owner sends a negative limit or limits of an unknown company
    Then it is refused
