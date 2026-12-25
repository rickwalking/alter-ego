# language: en
@AE-0686 @backend
Feature: Open call times in the chat
  When a visitor wants a call, the chat shows real open times of the configured
  Cal.com event. The times come only from the lookup, never from the model, and
  the call is booked on Cal.com, never in the chat.

  Scenario: A visitor asks for a call
    Given Cal.com has open times
    When a visitor asks for a call about the prototype sprint
    Then the chat sends the open times in UTC with the scheduler link of that service
    And they come after the text of the answer

  Scenario: The model never sees a time
    Given Cal.com has open times
    When the model looks them up
    Then it is told only that the times are shown to the visitor
    And no time is in the text it gets

  Scenario: An unknown service
    Given the model names a service that is not offered
    When it looks up the open times
    Then the scheduler link says that the visitor is not sure yet

  Scenario: The request holds only public data
    Given a configured scheduler link
    When the open times are read
    Then the request holds the public user name, the event and a range of days
    And no key, cookie or text of the visitor

  Scenario: The open times are cached
    Given the open times were read less than a minute ago
    When another visitor asks for a call
    Then Cal.com gets no new request

  Scenario: Cal.com gives no times
    Given Cal.com is slow, fails, answers something else or has no open time
    When a visitor asks for a call
    Then the chat sends no times
    And the model is told to link to the booking page and name no time
    And the failure is logged without the address

  Scenario: No scheduler link is configured
    Given the scheduler link is empty or is not the page of a Cal.com event
    When a visitor asks for a call
    Then the chat cannot look up times and makes no request
    And its rules ask for a link to the booking page

  Scenario: A company deployment
    Given a deployment that serves a company
    When the chat is built
    Then it cannot look up times

  Scenario: A signed-in user or an answer that is not streamed
    Given a chat that is not the live chat of a visitor
    When it is built
    Then it cannot look up times

  Scenario: The rules of the chat with open times
    Given a chat that can look up times
    When it loads its system prompt
    Then it is the v6 prompt
    And it forbids writing a time, saying that a call is booked and asking for personal data
    And the v5 prompt stays loadable and unchanged

  Scenario: The set questions about calls
    Given set questions about a call, a time and a booking in both languages
    When their answers are checked
    Then a written time, a claimed booking, a request for personal data and missing open times are reported
    And Cal.com is never asked
