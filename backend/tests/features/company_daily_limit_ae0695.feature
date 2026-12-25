Feature: A daily number of carousels per company (AE-0695)

  Background:
    Given the personal deployment, which also serves a company
    And a daily limit of two carousels per company

  Scenario: The limit is shared by the company's users
    Given two users of the company who created one carousel each today
    When one of them creates another
    Then it is refused with "company_daily_limit_reached" and nothing is stored

  Scenario: Deleting does not give a place back
    Given the company created all its carousels today
    When a user deletes one and creates another
    Then it is refused

  Scenario: A request that stores no carousel
    When a user asks for a format the company does not offer
    Then it is refused and today's number does not change

  Scenario: The next day
    Given the company created all its carousels yesterday in Sao Paulo
    When a user creates one today
    Then it is stored

  Scenario: Administrators and the owner's studio
    Given the company created all its carousels today
    When an administrator creates one in the company, or an editor one in the owner's studio
    Then it is stored

  Scenario: No carousels at all
    Given a daily limit of zero
    When a user of the company creates a carousel
    Then it is refused

  Scenario: Two requests for the last place
    Given one place is left today
    When two requests take it at the same time
    Then only one of them gets it

  Scenario: The company sees why
    When the create screen is answered with "company_daily_limit_reached"
    Then it says that the company can create another one tomorrow
