Feature: Choosing a company in the dashboard

  The personal installation may serve more companies. An administrator switches the
  dashboard to one of them, and the pages, the interface text and the lists follow.

  Scenario: No companies listed
    Given an installation that lists no companies
    When the owner opens the dashboard with a leftover choice
    Then there is no switcher, nothing is asked for and the pages are the personal ones

  Scenario: Only an administrator can choose
    Given an installation that serves a test company
    When an editor opens the dashboard
    Then there is no switcher
    And a choice left in the browser is removed and the pages are the personal ones

  Scenario: Choosing a company
    Given an administrator on an installation that serves a test company
    When the administrator opens the switcher and picks the company
    Then the choice is stored in a cookie and the create screen loads

  Scenario: Going back
    Given an administrator working as the test company
    When the administrator picks the personal studio
    Then the choice is removed and the dashboard loads

  Scenario: The keyboard
    Given an administrator on the switcher
    When it is opened, walked and closed with the keyboard
    Then every company is reachable and Escape returns to the button

  Scenario: The companies cannot be listed
    Given the request for the companies fails
    When the administrator opens the switcher
    Then it says so and offers a retry

  Scenario: The pages of a company
    Given an administrator working as the test company
    When the owner's pages are opened: chat, blog, knowledge, personas, rubrics, palettes, queue
    Then the create screen opens, and the sidebar does not list them

  Scenario: The public site
    Given an administrator working as the test company
    When a public page is opened
    Then it is the personal one

  Scenario: A choice that is not served
    Given a cookie that names a company the installation does not serve
    When the dashboard opens
    Then the choice is removed and the pages are the personal ones

  Scenario: Another tab changed the company
    Given a tab opened before the choice
    When the tab is used again
    Then it loads again as the chosen company

  Scenario: A carousel of another company
    Given a carousel of the test company
    When it is opened from the personal studio
    Then its screens use the company's wording and offer no publishing

  Scenario: Publishing for a listed company
    Given a listed company whose profile says it may publish
    When the publish step opens
    Then no publishing is offered
