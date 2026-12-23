# language: en
@AE-0676 @frontend @public
Feature: Services in the public chat
  The chat screen offers a question about the services and a way to book that
  does not depend on the AI. The backend answers from its own copy of the
  services, so the copy must match what the site publishes.

  Scenario: The backend copy matches the published services
    Given the services, prices, partner steps and partner terms the site publishes
    When they are compared with the backend copy
    Then every field is the same

  Scenario: A difference fails the test
    Given one published field with a different value
    When it is compared with the backend copy
    Then the comparison fails

  Scenario: Either side runs the comparison
    Given a pull request that changes only the backend copy
    Then the frontend checks run on it

  Scenario: Ask about the services in one tap
    Given a visitor on an empty chat
    When they choose the question about services
    Then it is sent in their language

  Scenario: An empty chat opens at its introduction
    Given a phone screen that does not fit every suggested question
    When the chat opens
    Then the introduction is in view, not the last question

  Scenario: The booking link is always visible
    Given a visitor on the chat screen
    When the chat is empty, has a long conversation or the screen is small
    Then the booking link is visible and opens the booking page

  Scenario: The AI is unavailable
    Given the model provider fails
    When the visitor sends a message
    Then the error is shown and the booking link still works
