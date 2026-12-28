Feature: Schedule an Instagram publish from the publish page
  The owner picks a day and time on the dashboard publish page and the carousel
  goes out on Instagram then, the same way the Telegram "Agendar" flow does.
  A carousel with an autopilot run is scheduled through its run; a carousel
  created on the dashboard (no run) gets a site schedule record.

  Scenario: Schedule an approved carousel for a recommended slot
    Given an approved carousel on the publish page
    When the owner picks tomorrow at 18:00 and confirms
    Then the publish page shows it scheduled for tomorrow 18:00
    And at 18:00 the carousel is published on Instagram

  Scenario: Schedule a carousel waiting at final review
    Given a carousel waiting at final review without an autopilot run
    When the owner schedules it for tomorrow at 18:00
    Then its final review is approved and nothing is published yet

  Scenario: Schedule a carousel that has an autopilot run
    Given a carousel whose autopilot run waits for the owner
    When the owner schedules it from the publish page
    Then the run is scheduled for that time with the reason "site_scheduled"
    And the Telegram card says it was scheduled from the site, with the scheduled buttons

  Scenario: A Telegram schedule shows on the publish page
    Given a carousel whose run was scheduled from Telegram for tomorrow 12:00
    When the publish page reads the Instagram status
    Then it shows the carousel scheduled for tomorrow 12:00

  Scenario: Reschedule a scheduled carousel
    Given a carousel scheduled for tomorrow 18:00
    When the owner picks the day after at 12:00
    Then the carousel is scheduled for the day after at 12:00 only

  Scenario Outline: Schedule an approved carousel whose run ended without a post
    Given an approved carousel whose autopilot run is <state>
    When the owner schedules it from the publish page
    Then the run is scheduled for that time and nothing is published yet

    Examples:
      | state          |
      | expired        |
      | publish_failed |

  Scenario: A run that ended is not scheduled without the approval
    Given a carousel that is not approved and whose autopilot run is expired
    When the owner schedules it from the publish page
    Then the schedule is refused and the run stays as it is

  Scenario: Cancel a schedule
    Given a carousel scheduled for tomorrow 18:00
    When the owner cancels the schedule
    Then the carousel is no longer scheduled and nothing is published at 18:00

  Scenario: Cancel a run's schedule from the site
    Given a carousel whose run is scheduled
    When the owner cancels the schedule on the publish page
    Then the run waits for the owner again
    And the Telegram card says the schedule was cancelled from the site, with the review buttons

  Scenario: Cancel when nothing is scheduled
    Given an approved carousel that is not scheduled
    When the owner cancels the schedule
    Then the request is refused with "not_scheduled"

  Scenario: Publish now while scheduled
    Given a carousel without a run scheduled for tomorrow 18:00
    When the owner clicks "Publicar agora"
    Then the carousel is published at once and the schedule is cleared

  Scenario: Refuse a time in the past
    Given an approved carousel on the publish page
    When the owner picks a time that already passed
    Then the schedule is refused with a message and nothing is stored

  Scenario: Refuse a time more than 30 days ahead
    Given an approved carousel on the publish page
    When the owner picks a time 31 days ahead
    Then the schedule is refused with a message and nothing is stored

  Scenario: Refuse a run that is not waiting for the owner
    Given a carousel whose run is still generating
    When the owner schedules it from the publish page
    Then the schedule is refused with "schedule_not_allowed"

  Scenario: A refused final-review approve keeps the review open
    Given a carousel whose final review approve is refused
    When the owner schedules it from the publish page
    Then the schedule is refused and nothing is stored

  Scenario: A carousel withdrawn before its time is not published
    Given a carousel scheduled for tomorrow 18:00
    When its final review is reopened before 18:00
    Then at 18:00 the schedule expires and nothing is published

  Scenario: A schedule fires once
    Given a carousel without a run whose time has come
    When two worker ticks run
    Then the carousel is published once and the schedule is gone

  Scenario: The publish page offers recommended days and times
    Given the owner opens the schedule picker
    Then seven days are offered, the best ones starred, each with its recommended times

  Scenario: Refuse a time without a UTC offset
    Given an approved carousel
    When a schedule arrives with a time that has no offset
    Then the request is rejected as invalid and nothing is stored

  Scenario: An anonymous caller cannot schedule
    Given an approved carousel
    When a caller without a session asks for slots, schedules or cancels
    Then every request is refused as unauthenticated and nothing is stored

  Scenario: Another editor cannot schedule someone else's carousel
    Given an approved carousel owned by one editor
    When another editor asks for slots, schedules or cancels
    Then every request is forbidden and nothing is stored

  Scenario: Due schedules fire earliest first
    Given two carousels without a run whose times have come
    When the worker reads the due schedules
    Then the earlier one comes first
