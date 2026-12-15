package org.example;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class IdentityTest {
  @Test
  void preservesValue() {
    assertEquals("starter", new Identity().identity("starter"));
  }
}
