Feature: Using the dashboard keeps a person signed in
  The session ends after 60 minutes. What a person does on a dashboard page renews
  it, so nobody is signed out in the middle of an edit. The API still asks for the
  password again after 12 hours.

  Scenario: The first thing a person does renews the session
    Given an open dashboard page
    When the person clicks, types, scrolls or touches
    Then the session is renewed once

  Scenario: A busy person renews at most every five minutes
    Given a session that was renewed a moment ago
    When the person keeps working for five minutes
    Then the session is renewed again only after them

  Scenario: Nobody at the page renews nothing
    Given an open dashboard page
    When nobody does anything for an hour
    Then no renewal is sent

  Scenario: A failed renewal is tried again after a minute
    Given a renewal that was refused or did not reach the API
    When the person does something a minute later
    Then the session is renewed again

  Scenario: Work inside the drawn slide counts too
    Given a slide in the editor, drawn in its own frame
    When the person clicks or types in it
    Then the page counts it as activity

  Scenario: Signing out drops a renewal under way
    Given a renewal without an answer yet
    When the person signs out
    Then the renewal is cancelled and none starts until the answer

  Scenario: A password change drops a renewal under way
    Given a renewal without an answer yet
    When the person changes their password
    Then the renewal is cancelled
    And renewals go on after the change

  Scenario: A renewal that never got an answer is dropped by the next one
    Given a renewal without an answer for five minutes
    When the person goes on working
    Then the old renewal is cancelled before the new one is sent

  Scenario: Another open page drops its renewal too
    Given two open dashboard pages, one with a renewal without an answer yet
    When the person signs out on the other one
    Then the renewal is cancelled

  Scenario: Leaving the dashboard stops the renewals
    Given a dashboard page that is closed
    When the person clicks on another page
    Then no renewal is sent
