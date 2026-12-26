Feature: A model that thinks first still answers
  As a person who asks for other words
  I want the writer to have room for its answer after thinking
  So that it does not say that it cannot be reached

  Scenario: The writer has room to think before it answers
    Given a model that counts its thinking as part of its answer
    When other words are asked
    Then the model may use as many tokens as for the other texts

  Scenario: The log says why an answer was empty
    Given a model that used up its tokens before it wrote a word
    When the queue tries it again
    Then the log says that the limit was the reason
