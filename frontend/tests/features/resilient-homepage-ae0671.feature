# language: en
@AE-0671 @frontend @public
Feature: Resilient homepage
  The homepage shows its content without JavaScript, and quickly when the
  backend does not answer. Motion is an enhancement, never a condition for
  reading the page.

  Scenario: JavaScript is disabled
    Given a browser without JavaScript
    When the homepage opens
    Then every section is visible

  Scenario: The backend never replies
    Given a backend that accepts connections and never replies
    When the homepage opens
    Then it renders within 3 seconds without the posts section

  Scenario: The backend stalls in the middle of a reply
    Given a backend that sends the response headers and never the body
    When the homepage feeds are loaded
    Then they come back empty within the time limit

  Scenario: The backend refuses connections
    Given a backend that refuses connections
    When the homepage opens
    Then it renders within 3 seconds without the posts section

  Scenario: Only the carousel feed hangs
    Given published posts
    And a carousel feed that never replies
    When the homepage feeds are loaded
    Then the published posts are still returned

  Scenario: The feed has no posts
    Given a backend with no published posts
    When the homepage opens
    Then the posts section is left out

  Scenario: The feed has posts
    Given published posts
    When the homepage opens
    Then the latest posts are shown

  Scenario: Reduced motion is on
    Given a visitor who prefers reduced motion
    When the homepage opens
    Then every section is visible without animation

  Scenario: Sections below the fold animate in on scroll
    Given a visitor with JavaScript and motion allowed
    When a section below the fold is scrolled into view
    Then it fades in

  Scenario: A section already on screen is never hidden
    Given a visitor with JavaScript and motion allowed
    When the homepage finishes loading
    Then a section that is already on screen stays visible

  Scenario: Other pages keep their feed behaviour
    Given a page that sets no feed time limit
    When it fetches a feed
    Then the request carries no time limit
