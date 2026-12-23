# language: en
@AE-0673 @frontend @public
Feature: Partner page
  One page that an agency owner can send to a delivery lead. It works without
  JavaScript and without the backend.

  Scenario Outline: Steps and terms
    Given a visitor reading in <language>
    When the partner page opens
    Then it shows the steps of the first engagement in order
    And it shows every term of the partnership
    And it names no price and no response time
    Examples:
      | language   |
      | English    |
      | Portuguese |

  Scenario: Terms that the steps state
    When the partner page opens
    Then its steps state the mutual NDA, the small first step and a rate for each project

  Scenario: Ask for a partnership call
    Given an agency owner on the partner page
    When they ask for a call
    Then the booking page has the partnership selected

  Scenario: Sample deliverable
    When the partner page shows the sample deliverable
    Then it says the sample is about my own product, not client work

  Scenario: Shared link in English
    Given a browser set to Portuguese
    When it opens the partner page with lang=en
    Then the page is in English

  Scenario: Invalid language
    Given a browser set to Portuguese
    When it opens the partner page with a language the site does not have
    Then the page is in Portuguese

  Scenario: The backend is down
    Given the backend refuses connections or does not answer
    When the partner page opens
    Then all its content is shown

  Scenario: Keyboard only
    When a visitor uses only the keyboard
    Then they can ask for a call and see where the focus is

  Scenario: Small and large screens
    When the partner page opens at 375, 768 or 1440 pixels
    Then nothing overflows sideways

  Scenario: Not in the menu yet
    When the homepage opens
    Then its menu does not link the partner page

  Scenario: Company deployment
    Given a deployment that serves a company profile
    Then the partner page is not served
