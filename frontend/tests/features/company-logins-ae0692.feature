Feature: A company's own users in the studio

  The installation serves its owner and other companies. A user created for one
  company signs in to that company's studio and sees nothing else.

  Scenario: A company's user opens the studio
    Given a user of the test company
    When they open a page of the studio
    Then it is the company's page, whatever choice the browser holds

  Scenario: The owner's pages
    Given a user of the test company
    When they open the owner's dashboard, analytics, queue or user list
    Then the company's create screen opens, or the refusal page for the user list

  Scenario: The company is no longer served
    Given a user of a company this installation no longer serves
    When they open any page of the studio
    Then they get the refusal page, never the owner's studio
    And they can still open the login page

  Scenario: No choice to follow
    Given a user of the test company
    When the browser holds another company's choice or none
    Then the page does not load again and there is no switcher

  Scenario: A malformed company in the session
    Given a session whose company is not a text
    When a page is opened
    Then the session is refused

  Scenario: Creating a user for a company
    Given an administrator on the create-user dialog
    When they pick a company
    Then the role is locked to editor and the company is sent

  Scenario: Creating a user for the own studio
    Given an administrator on the create-user dialog
    When they leave the studio as it is
    Then no company is sent

  Scenario: An installation without companies
    Given an installation that serves no companies
    When an administrator opens the create-user dialog
    Then there is no studio field

  Scenario: The companies cannot be listed
    Given the request for the companies fails
    When an administrator opens the create-user dialog
    Then the dialog says so

  Scenario: The user list shows the company
    Given a user of the test company in the list
    Then the row names the company
    And editing the user keeps the role locked

  Scenario: The first sign-in of a company's user
    Given a company's user who must change the password
    When the change-password page asks for the company's name and is refused
    Then the page stays open and the password can be changed
    And the company's name appears once it is changed
