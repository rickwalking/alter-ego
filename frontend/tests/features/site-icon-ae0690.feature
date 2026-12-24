@AE-0690 @frontend
Feature: Site icon

  Scenario: The personal site shows its own icon
    Given the personal deployment
    When a page opens
    Then the browser tab shows the site's P mark
    And a phone's home screen uses the same mark

  Scenario: A company never shows the personal icon
    Given a deployment that serves a company profile
    When a page opens
    Then the browser tab shows a neutral icon
    And the personal icon files are not found
