Feature: Beta rehearsal in the studio

  Scenario: The pictures are drawn by the template
    Given a company's carousel whose template draws its own pictures
    When the images step is ready for review
    Then the presenter can approve it at once, with no image to wait for

  Scenario: The pictures are generated
    Given a carousel whose slides take generated images
    When the images step has no image yet
    Then the approval waits for the first image, as before

  Scenario: A company sees only what it uses
    Given a company deployment, which has no blog and no LinkedIn post
    When the presenter reviews the carousel and opens its files
    Then no blog or LinkedIn tab and no blog preview is offered

  Scenario: A company reads finished text
    Given slide copy with emphasis marks, in either language
    When the presenter reads it on a company deployment
    Then the emphasis is bold, the marks are gone and the slide type is in words

  Scenario: A long source is folded
    Given a source with more passages than fit at a glance
    When a company deployment shows the research
    Then the passages open on demand

  Scenario: The personal studio stays as it was
    Given the personal deployment
    When the owner reviews a carousel
    Then every tab, the blog preview, the stored text and the open list are there

  Scenario: The downloaded images open on any computer
    Given a carousel whose title has characters Windows does not accept
    When its images are downloaded
    Then the file and its folder have a name without them

  Scenario: The personal site names the images as before
    Given a carousel of the personal site whose title has a question mark
    When its images are downloaded
    Then the name keeps every character it had before
