Feature: Ask for a new picture for one slide, in the look of the slide

  Scenario: The new picture is offered first
    Given a carousel with its pictures
    When a person says what a slide should show and chooses a style
    Then the page shows that the designer is at work
    And then the new picture, while the slide keeps its present one

  Scenario: The new picture is used
    Given an offered picture
    When the person uses it
    Then only this slide shows it, seen whole
    And it can be undone

  Scenario: What was not done
    When the designer left out a part of the wish
    Then their words stand next to the picture

  Scenario: Ask again
    Given an offered picture
    When the person asks for another one
    Then the form opens with the style chosen before

  Scenario: The designer asks back
    When the wish was unclear
    Then their question is shown above the form with the same wish
    And the person can leave it

  Scenario: The picture was not drawn
    When a picture could not be drawn
    Then the page says why and keeps the wish

  Scenario: The wish is refused
    When the server does not take the wish
    Then the page says why and keeps the words

  Scenario: Few pictures are left
    When five or fewer pictures are left
    Then the page says how many
    And without any left nothing can be sent

  Scenario: The answers cannot be read
    When the asked pictures cannot be read
    Then the page says so and can try again

  Scenario: No place for a picture
    When the slide shows no picture
    Then none can be asked for

  Scenario: Below the editor
    When the pictures of a carousel are reviewed
    Then the page says that other pictures are asked for in the editor

  Scenario: A large photo is sent
    When a person sends a photo larger than a slide needs
    Then it is made smaller before it is sent
    And a photo the browser cannot read is sent as it is
