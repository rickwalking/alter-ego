Feature: Ask for a new picture for one slide, inside the editor
  A person says what they want and in which style. The picture is drawn aside, and only
  that slide changes, once they use it.

  Scenario: A new picture in another style
    Given a carousel with its pictures
    When a person asks for a picture on slide 3 in any of the six styles
    Then it is drawn in that style and offered for slide 3
    And no slide has changed

  Scenario: The same picture with a small change
    Given a slide with a picture drawn for this carousel
    When a person wants the same without one thing
    Then the present picture is changed instead of drawing another one

  Scenario: A small change in another style
    When a person wants a small change and another style
    Then the change is asked for together with that style

  Scenario: A small change on a photo somebody sent
    Given a slide that shows a photo of the person
    When they want something taken out of it
    Then they are told that only drawn pictures are changed
    And nothing is drawn

  Scenario: An asked picture is changed again
    Given an asked picture used on a slide
    When a person wants a change on it
    Then that picture is changed

  Scenario: A part of the wish is not done
    When a person wants a real person in the picture
    Then the picture comes with words about what was not done

  Scenario: The wish is unclear
    When nobody can tell what the person wants
    Then a question comes back
    And no picture is counted

  Scenario: The picture cannot be drawn
    When the wish cannot be read or no service draws it
    Then the request ends with the reason
    And no picture is counted

  Scenario: The server restarts meanwhile
    Given a request without a sign of life for more than two minutes
    When its slide is looked at
    Then it is told as interrupted

  Scenario: Too many at once
    When a second picture is asked for on a slide that waits for one
    Then it is refused
    And so is a fourth slide, or a picture beyond the limit of the carousel

  Scenario: Slides without pictures
    When a picture is asked for before the pictures were made, or for a template that draws its own
    Then it is refused

  Scenario: Finished slides whose pictures are gone
    Given a finished carousel without any of its pictures
    When a picture is asked for one of its slides
    Then it is drawn and offered

  Scenario: The carousel of another company
    When somebody of another company asks for a picture or reads the answers
    Then it is refused

  Scenario: The image service fetches the picture it changes
    Given a picture that is being changed
    When the image service asks for it with its token
    Then it gets the picture
    And nothing once the change has ended

  Scenario: The first image service fails
    When the image bridge cannot change a picture
    Then the other service is asked

  Scenario: An agent only asks back
    When a person's feedback is answered with a question
    Then the round does not count
    And a round of the autopilot or one that changed something does

  Scenario: A new version of the files
    Given pictures that were chosen and left again
    When a version of the files is made
    Then it holds only the chosen pictures its slides show

  Scenario: A large photo is sent
    When a person sends a photo larger than a slide needs
    Then it is kept in the size of the large files
