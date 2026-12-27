Feature: A password form sends what its fields show

  Scenario: The browser fills the form before the page is ready
    Given a browser that filled in the email and password before the page was ready
    When the person signs in
    Then the request carries what the fields show

  Scenario: What was filled in stays after a refusal
    Given a sign-in with a wrong password
    When the server refuses it
    Then the fields keep what they held

  Scenario: Fields the server cannot read are not called wrong
    Given a sign-in without a full email
    When the server cannot read it
    Then the page asks for the email and the password and does not call them wrong

  Scenario: The browser fills in the current password
    Given a browser that filled in the fields of the change-password form
    When the person sends it
    Then the request carries what the fields show
