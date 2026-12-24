@AE-0689 @backend @carousel
Feature: Varied automatic covers (AE-0689)
  Automatic covers take the least recently used library photos and a written
  scene with its own clothes, pose, place and light. The scene is written in the
  background task, so the run never waits for it, and any failure falls back to
  the carousel's title. Covers the owner asks for by hand keep their photos,
  direction and prompt.

  Scenario: Every photo gets its turn
    Given a library of nine photos
    When three automatic covers are generated
    Then each photo was used once

  Scenario: The oldest use comes back first
    Given every photo of the library was already used
    When the next automatic cover starts
    Then it takes the three photos whose last use is the oldest

  Scenario: Two carousels starting together do not share photos
    Given a library of nine photos
    When two automatic covers start at the same time
    Then no photo goes with both

  Scenario: Another owner's covers do not count
    Given another owner used photos and scenes
    When the photos and the latest scenes are read
    Then only those of the carousel's owner are found

  Scenario: Another company's covers do not count
    Given the owner has a cover on another company's carousel
    When the latest scenes are read
    Then only those of the carousel's company are found

  Scenario: A company's carousel gets no automatic cover
    Given a carousel of a company other than the deployment's own
    When an automatic cover or a preview is asked for
    Then it is refused, because the photo library is the owner's

  Scenario: A different scene
    Given the latest cover shows a black jacket at a desk
    When the next automatic cover starts
    Then its direction asks for other clothes, another pose and another place
    And it names clothes, a pose, a place and light

  Scenario: The prompt says what to avoid
    Given the latest covers have scenes
    When the scene prompt is rendered
    Then it lists their clothes, poses and places as data

  Scenario: The scene call asks for few ideas and waits longer
    Given the fast model needs about a minute for six ideas
    When a scene is written
    Then the prompt asks for two ideas and each of the two calls may take 60 seconds
    And "Mais ideias" still asks for six ideas in 12 seconds

  Scenario: A cover whose scene took two minutes is not given up
    Given a pending generation whose scene took both calls
    When stale generations are failed
    Then it still has the whole bridge time to start

  Scenario: The clothes follow the scene
    When the instruction of an automatic cover with a scene is rendered
    Then clothes, pose, place and light come from the direction
    And face, hair, skin tone and build come from the photos

  Scenario: The scene is kept for the next covers
    When a scene is written
    Then it is stored with the generation, whose hash is the direction's

  Scenario: A failed cover's scene is not avoided
    Given the latest generation failed
    When the latest scenes are read
    Then its scene is not among them

  Scenario: The scene cannot be written
    Given the text model does not answer, answers late or answers no usable scene
    When an automatic cover starts
    Then the cover is generated from the title with the previous instruction

  Scenario: The scene cannot be stored
    Given the database refuses the scene
    When an automatic cover starts
    Then the cover is generated from the title with the previous instruction

  Scenario: The scene never describes the person
    Given the model names the owner or describes age, body or ethnicity
    When the scene is checked
    Then it is refused

  Scenario: A brief that dresses the person in something else is refused
    Given the model names one outfit and its brief describes another
    When the scene is checked
    Then it is refused

  Scenario: The scene call is traced
    When a scene is written
    Then the Langfuse trace carries the phase, agent, user, carousel and content type

  Scenario: A cover asked for by hand does not change
    When the owner generates a cover by hand
    Then the photos, the direction and the instruction are the ones they chose

  Scenario: The choices are previewed without the image service
    Given a carousel and a list of topics
    When the preview runs
    Then it prints the photos and the direction of each topic
    And nothing is stored and no image is asked for

  Scenario: The documented command starts on its own
    When the documented command runs with --help in a new process
    Then it prints its options

  Scenario: Samples are generated for the owner
    Given a finished carousel of the owner
    When the preview runs with the generate option
    Then each topic's cover is generated and offered in the carousel's cover picker
    And slide 1 does not change
