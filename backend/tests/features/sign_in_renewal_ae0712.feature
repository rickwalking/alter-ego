Feature: A person who is working stays signed in
  As someone who edits carousels
  I want my sign-in to go on while I use the page
  So that I am not signed out in the middle of an edit

  Scenario: A renewal gives the session another hour
    Given a person signed in 50 minutes ago
    When the sign-in is renewed
    Then the session cookie has a new token that ends in 60 minutes
    And the cookie has the same attributes as after the login
    And the token is not in the answer

  Scenario: A renewal never goes past 12 hours after the password
    Given a person who entered the password 11 hours and 30 minutes ago
    When the sign-in is renewed
    Then the new token ends 12 hours after the password was entered

  Scenario: Renewing again does not move the maximum
    Given a sign-in that was renewed before
    When it is renewed again
    Then the new token still says when the password was entered

  Scenario: After 12 hours the password is needed again
    Given a token of a person who entered the password 12 hours ago
    When a renewal is asked for
    Then it is refused with 401 and no cookie is set

  Scenario: 60 minutes without use end the sign-in
    Given a token that ended because nobody renewed it
    When a renewal is asked for
    Then it is refused with 401 and no cookie is set

  Scenario: A token from before renewals counts from when it was issued
    Given a token that does not say when the password was entered
    When the sign-in is renewed
    Then its maximum time counts from when that token was issued

  Scenario: A changed password ends the renewals of every other session
    Given a person signed in on two sessions
    When the password is changed on one of them
    Then the other one is refused a renewal

  Scenario: A deactivated account is refused a renewal
    Given a signed-in person whose account is deactivated
    When a renewal is asked for
    Then it is refused with 401 and no cookie is set

  Scenario: After signing out there is nothing to renew
    Given a person who signed out in this browser
    When a renewal is asked for
    Then it is refused with 401 and no cookie is set

  Scenario: A new password starts a new maximum time
    Given a person who entered the password hours ago
    When they change the password
    Then the 12 hours count from the change
