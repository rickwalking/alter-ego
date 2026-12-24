# Ticket: AE-0443 — landing copy, card links, header and hero badge
# Owner request 2026-10-20. Copy is reviewed in both locales; no counts
# are claimed.

Feature: Landing page truth and public header
  As a visitor
  I want the landing page to make only true claims and have a clear header
  So that I can trust the page and reach the content I came for

  Background:
    Given I am on the landing page

  # ---------------------------------------------------------------------------
  # Public header
  # ---------------------------------------------------------------------------

  Scenario: The public header does not offer Login
    When the public header renders
    Then the header navigation does not contain a "Login" link
    But the login page is still reachable by its direct URL

  # ---------------------------------------------------------------------------
  # Hero
  # ---------------------------------------------------------------------------

  Scenario: The hero no longer shows the version badge
    When the hero renders
    Then the hero does not show "Alter-Ego v2.0"
    And the hero still shows the main heading and CTAs

  # ---------------------------------------------------------------------------
  # Copy review, pt/en in sync
  # ---------------------------------------------------------------------------

  Scenario: Landing copy is complete and in sync in both locales
    Then every landing translation key exists in both pt and en
    And neither locale contains the removed hero version badge key
    And neither locale contains the removed stats

  Scenario: Landing copy makes no overclaim
    Then the hero subtitle does not claim the assistant knows everything
    And the latest-posts subtitle describes carousels, not blog posts
