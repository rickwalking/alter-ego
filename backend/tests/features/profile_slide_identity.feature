Feature: Profile identity on slides
  The name, handle, site, avatar and CTA sentence on the slides come from the
  profile stored on the carousel. What a profile does not declare is not drawn.

  Scenario: Insurance CTA
    Given a seguros-de-vida carousel
    When its deck is rendered in PT and EN
    Then the last slide shows the profile's name, handle and sentence
    And nothing in the page identifies the owner of the personal profile

  Scenario: Personal CTA is unchanged
    Given a pedro carousel
    When the CTA slide is rendered
    Then the HTML equals the baseline golden

  Scenario: A profile without a website
    Given a profile that declares no website
    When either CTA layout is rendered
    Then there is no website element

  Scenario: The project's own creator wins
    Given a carousel with its own creator name, handle and avatar
    When the CTA slide is rendered
    Then it shows them, with the profile's website

  Scenario: The caption line names the project's own handle
    Given a carousel with its own handle and no creator name
    When its deck is rendered
    Then the caption line starts with that handle

  Scenario: Missing avatar
    Given a profile without an approved avatar
    When the final review is approved
    Then it is blocked with carousel_avatar_missing

  Scenario: Publishing from the site without the avatar
    Given a carousel at final review without its required avatar
    When the owner publishes it now from the site
    Then the answer is 409 carousel_avatar_missing
    And the carousel is not approved and nothing is posted

  Scenario: Scheduling from the site without the avatar
    Given a carousel at final review without its required avatar
    When the owner schedules it from the site
    Then the answer is 409 carousel_avatar_missing
    And no schedule is stored

  Scenario: Approving from Telegram without the avatar
    Given a carousel at final review without its required avatar
    When the owner approves it from Telegram
    Then the review stays open and the message names the avatar

  Scenario: Exported images carry no personal metadata
    Given artwork whose file metadata names the owner of the personal profile
    When the export assets are prepared
    Then the file no longer names them

  Scenario: Export copies only the profile's avatar
    Given a seguros-de-vida carousel
    When its export assets are prepared
    Then the personal photo is not copied

  Scenario: The fallback persona is the profile's
    Given no configured autopilot persona
    When the persona is looked up
    Then the name comes from the deployment's profile
