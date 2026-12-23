Feature: Studio per deployment

  Each business has its own deployment. The studio shows that one business: a
  company never sees the personal site, name, photo or theme, and the personal
  studio stays as it is.

  Scenario: Insurance deployment
    Given a deployment that serves seguros-de-vida
    When an operator opens the create screen
    Then only the insurance formats, sources and visual are shown
    And the default format and audience come from the profile

  Scenario: The company's request names no persona
    Given a deployment that serves seguros-de-vida
    When an operator creates a carousel
    Then the request carries the topic, audience and format
    And it names no persona or rubric, so the server uses the company's own

  Scenario: Personal deployment looks the same
    Given a deployment that serves pedro, or that names no profile
    When the create screen opens
    Then the current modes, persona and neon theme are shown
    And the studio does not ask for a business profile

  Scenario: Profile cannot be loaded
    Given the profile request fails
    When the create screen opens
    Then an error with a retry is shown and creation is disabled

  Scenario: A company deployment shows no personal identity
    Given a deployment that serves seguros-de-vida
    When a visitor reads the login page, page titles, sidebar or interface text
    Then no personal name, photo, domain or neon wording is there

  Scenario: The personal site is off on a company deployment
    Given a deployment that serves seguros-de-vida
    When someone opens a public page, the chat or the blog
    Then they are sent to the create screen, or to login without a session
    And personal files and the sitemap are not found
    And search engines are told not to index anything

  Scenario: Publication is off
    Given a carousel of a profile that may not publish
    When the operator opens the publish step
    Then it says publication is off and offers the files to download
    And no publish, schedule or blog action is offered
