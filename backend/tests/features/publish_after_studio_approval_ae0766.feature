Feature: Publish a carousel of the autopilot that was approved in the studio
  As the owner who approved a carousel in the studio
  I want "Publicar agora" to post it on Instagram
  So that the autopilot that made it does not stand in the way

  Scenario Outline: An approved carousel is published wherever its run stands
    Given an approved carousel whose autopilot run is <state>
    When the owner publishes it to Instagram from the site
    Then the run moves to publishing, the carousel is released and posted once

    Examples:
      | state          |
      | awaiting_owner |
      | scheduled      |
      | publish_failed |
      | expired        |

  Scenario: A second press does not post twice
    Given an approved carousel the owner has just published
    When the owner publishes it again
    Then the answer is the post that is already out, and nothing new is posted

  Scenario: An approved carousel without a run is published as before
    Given an approved carousel that no autopilot run made
    When the owner publishes it to Instagram from the site
    Then it is posted and no run is moved

  Scenario Outline: A run that is not the owner's to publish stays closed
    Given an approved carousel whose autopilot run is <state>
    When the owner publishes it to Instagram from the site
    Then the route answers 409 "autopilot_run_not_publishing" and nothing is posted

    Examples:
      | state     |
      | reworking |
      | rejected  |

  Scenario: Somebody else moved the run first
    Given a tap on Telegram that moved the run at the same moment
    When the site tries to move it
    Then the site leaves the run alone and releases nothing

  Scenario: The carousel cannot be released
    Given an approved carousel whose release is refused
    When the owner publishes it to Instagram from the site
    Then its run is marked as failed and nothing is posted
