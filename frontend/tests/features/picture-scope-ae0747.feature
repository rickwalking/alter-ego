Feature: A person ticks the pictures that are made again

  Scenario: Only slides with a picture can get a tick
    Given a carousel where three slides have a picture
    When a person looks at the form for other pictures
    Then only these three can get a tick

  Scenario: Nothing is sent without a tick
    Given a wish and no ticked slide
    When the person sends it
    Then the page asks for a tick and sends nothing

  Scenario: The ticked slides are sent
    Given a wish and two ticked slides
    When the person sends it
    Then the request carries these two slides

  Scenario: The page says what will be made before it is sent
    Given the form for other pictures
    When a person ticks two slides
    Then the page says that only these two will be made again

  Scenario: All pictures are picked at once
    Given the form for other pictures
    When the person ticks "All"
    Then every slide with a picture has a tick

  Scenario: A template that draws its own pictures offers none
    Given a company template that draws every picture itself
    When its slides are reviewed
    Then no other pictures are offered

  Scenario: The designer says which pictures changed
    Given pictures that were made again
    When the person reviews them
    Then the designer says what was done and names the slides
