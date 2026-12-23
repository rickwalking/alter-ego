Feature: Only a cleared business profile may publish

  A carousel is published only when the profile the deployment runs now and the
  profile frozen with the carousel both allow it. Anything unknown is refused.

  Scenario Outline: Insurance decks cannot be published
    Given an approved seguros-de-vida carousel on its own deployment
    When <path> tries to publish it
    Then it is refused before any provider call
    And the refusal is stored in the audit log

    Examples:
      | path                    |
      | the publish button      |
      | the site release        |
      | the publish page picker |
      | a Telegram button       |
      | a scheduled job         |
      | the autopilot           |

  Scenario: Publication turned off after the deck was scheduled
    Given a carousel frozen and scheduled while its profile allowed publication
    And the deployment's profile no longer allows it
    When the scheduled job runs
    Then it is refused before any provider call

  Scenario: The deck was created before its profile was cleared
    Given a carousel frozen while its profile did not allow publication
    And the deployment's profile now allows it
    When it is published
    Then it is refused

  Scenario: Unreadable snapshot
    Given a carousel whose stored profile cannot be read or has no publication field
    When it is published
    Then it is refused

  Scenario: Personal publishing is unchanged
    Given an approved pedro carousel, with or without a stored profile
    When it is published
    Then it follows the current flow

  Scenario: Reels and ads of a deployment that is not cleared
    Given the insurance deployment with personal Meta credentials copied by mistake
    When a post, a story, a reel or an ad is sent
    Then nothing reaches Meta and the call fails without a retry

  Scenario: A running ad can still be stopped
    Given an ad that runs when the profile loses its clearance
    When the owner stops it
    Then the pause reaches Meta

  Scenario: Blog posts of a deployment that is not cleared
    Given an approved blog post on the insurance deployment
    When it is published, scheduled or its scheduled time arrives
    Then it is refused and stays approved

  Scenario: Public pages hide the decks of a profile that is not cleared
    Given a carousel and a blog post marked public
    When the deployment's profile or the stored profile does not allow publication
    Then the gallery, the viewer, the images and the public blog do not show them

  Scenario: A profile with claim rules cannot be switched on by hand
    Given the insurance profile with publication enabled in its file
    When the application starts without a broker registration or an approval
    Then startup fails and names the field
    And it also fails with both, until the claims are checked again before publishing

  Scenario: A new publish path needs the check
    Given a function that sends to a provider or marks something as public
    When it does not call the publication check
    Then the architecture test fails
