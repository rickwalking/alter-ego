Feature: The rubrics page and the choice of a rubric in a company

  Scenario: The page of a company
    Given a person of a company opens the rubrics
    Then they see the rubric of the studio, marked as the usual one and without a way to change it
    And the page says that the legal and insurance rules are not part of a rubric and always count

  Scenario: A rubric in plain words
    When they add a rubric
    Then the form asks for the name, the criteria, their weight and their minimum
    And it does not ask for what only the personal studio uses

  Scenario: A copy
    When they copy the rubric of the studio or one of their own
    Then the form opens with its criteria and a name that says it is a copy

  Scenario: A change says what it touches
    When they change or remove a rubric
    Then they read that carousels made before keep the criteria they had

  Scenario: Somebody else removed it
    Given the rubric was changed or removed in another window
    When they save it
    Then they read so in words, and nothing they wrote is lost

  Scenario: Limits in the form
    When a text is too long or there are too many criteria
    Then the form says so before it is sent

  Scenario: The choice in the create form
    Given the company has rubrics of its own
    When a person creates a carousel
    Then the rubric of the studio is chosen, and nothing is sent about it
    And one of the company's own is sent when it is chosen

  Scenario: No rubrics yet, or none could be read
    Given the company has none of its own, or the list fails
    Then a carousel can still be created with the rubric of the studio

  Scenario: The personal page stays as it is
    When the owner opens the rubrics
    Then the page, its fields and its requests are as before

  Scenario: A chosen cover photo is taken off in the editor
    Given no picture was generated for the slide
    When the person looks at the photo of the slide
    Then the button says that it takes the photo off, and that another picture can be asked for
    And it does not promise an original picture
