Feature: Companies in one dashboard

  The personal deployment may serve more companies. An administrator chooses one, and
  the choice travels in a cookie. The choice decides what a new carousel belongs to and
  which carousels are listed. A stored carousel follows the company stored on it.

  Scenario: No companies listed
    Given an installation that lists no companies
    When a request brings no choice, or the installation's own
    Then it works as the installation, which is the only choice there is
    And a company it does not serve is refused

  Scenario: A wrong list stops startup
    Given a list with an unknown company, the installation's own, or a draft in production
    When the installation starts
    Then it refuses to start and names the problem

  Scenario: A company installation lists companies
    Given an installation of one company
    When its list of companies is not empty
    Then it refuses to start

  Scenario: Choosing a company
    Given an administrator on an installation that serves a test company
    When the administrator chooses it and creates a carousel
    Then the carousel belongs to the test company, with its persona and rubric
    And it is only in the list and the board of the test company, not in the calendar

  Scenario: A forged choice
    Given a user who is not an administrator
    When a request asks for the test company
    Then it is refused

  Scenario: A choice that is not served
    Given an administrator
    When a request asks for a company the installation does not serve
    Then it is refused and no other company answers

  Scenario: A stale choice after the session ended
    Given a choice left in the browser of a signed-out visitor
    When a public page or the login asks the server
    Then the answer is the usual one

  Scenario: The owner's data in a company
    Given an administrator who chose the test company
    When a request asks for documents, personas, rubrics, palettes, photos, the calendar or the queue
    Then it is refused

  Scenario: The company's persona and rubric stay out of the owner's
    Given the test company has a persona and a rubric
    When the owner lists personas and rubrics or creates a carousel
    Then neither is listed, and neither can be used, read, changed or deleted by its id

  Scenario: The owner's persona stays out of the company
    Given the owner has a persona and a default rubric
    When a carousel of the test company asks for them
    Then it is refused

  Scenario: A carousel of another company
    Given a carousel of the test company
    When it is opened, edited or generated while no company is chosen
    Then it follows the test company

  Scenario: Publishing for a listed company
    Given a listed company whose profile allows publication
    When one of its carousels is published or asked for on a public page
    Then it is refused

  Scenario: The owner's chat and a company's carousel
    Given a carousel of the test company
    When a chat is opened on it, or a chat tool names it
    Then it is refused

  Scenario: The worker has no choice
    Given a carousel of the test company in the queue
    When the worker generates it
    Then it follows the test company

  Scenario: The test company differs from the insurance one in its name only
    Given the profiles of the insurance company and of the test company
    When they are compared
    Then rules, prompts and template are the same
    And no registration or approval is claimed
