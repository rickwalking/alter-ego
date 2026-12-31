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

  Scenario: Only listed pages and files are served
    Given a deployment that serves seguros-de-vida
    When someone opens a page or file that is not on the company's list
    Then a page leads to the create screen and a file is not found
    And an encoded address does not get around the list

  Scenario: Every studio sees the picture of every design
    Given a company deployment, or a company on the studio's own address
    When the create form lists the slide designs
    Then the picture of each design is served
    And no other file of the public folder is opened by it

  Scenario: A viewer on a company deployment
    Given a signed-in user who may only view
    When they are sent to the create screen
    Then they land on the dashboard, not in a loop of refusals

  Scenario: No format the screen can create
    Given a profile whose formats all need inputs the screen does not ask for
    When the create screen opens
    Then it says so and creation is disabled

  Scenario: Publication is off
    Given a carousel of a profile that may not publish
    When the operator opens the publish step
    Then it says publication is off and offers the files to download
    And no publish, schedule or blog action is offered
    And no calendar or blog editor is offered, and no text says it can be published
