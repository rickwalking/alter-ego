Feature: An approval never leaves out changes made in the editor

  Scenario: The autopilot meets changes at the pictures
    Given a carousel whose pictures wait for an approval
    And changes saved in the slide editor
    When the autopilot would approve them
    Then nothing is approved
    And the run stops with that reason, once

  Scenario: An approval on Telegram meets changes
    Given a carousel at its final review
    And changes saved in the slide editor that the files do not have
    When the owner approves on Telegram
    Then nothing is approved, and the answer says why

  Scenario: The changes are undone
    Given a carousel with a saved draft that changes nothing
    When it is approved
    Then the approval goes on as before

  Scenario: Another version is asked for
    Given a carousel with changes saved in the slide editor
    When a new version is asked for instead of an approval
    Then the request goes on as before

  Scenario: More points than the slide draws
    Given a list of a slide
    When it gets a fifth point
    Then the slide is held
    And a list that always had five is not
