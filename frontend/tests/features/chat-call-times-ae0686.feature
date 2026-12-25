# language: en
@AE-0686 @frontend @public
Feature: Open call times in the chat
  The chat shows the open times it gets from the backend as links to the Cal.com
  form, in the visitor's time zone and language.

  Scenario: The times are shown under the answer
    Given an answer that comes with open times
    When the answer is complete
    Then a few times on the next open days are shown under it, as links
    And they stay there when the conversation goes on

  Scenario: Times in the visitor's time zone and language
    Given a visitor in another time zone
    When the times are shown
    Then the days and hours are the visitor's own, in the visitor's language
    And the time zone is named

  Scenario: Pick a time
    When the visitor picks a time
    Then the Cal.com form opens in a new tab with that time and the service
    And the page says that the call is booked only after confirming there

  Scenario: No time suits the visitor
    When the visitor asks for more times
    Then the calendar on Cal.com opens with the service

  Scenario: An answer without times
    Given an answer that comes without open times
    Then no time and no empty box is shown

  Scenario: Times that cannot be trusted
    Given times that are malformed or a link to another site
    When the answer arrives
    Then they are left out and the answer is shown as usual
