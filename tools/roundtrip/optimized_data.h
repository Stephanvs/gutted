// Include after the original and recovered C. Each traversal uses its own
// nodes so the host can follow native pointers at the target's field offsets.
#ifdef GUT_I386
#define NEXT_MEMBER field_44
#define TEMP_MEMBER field_36
enum { next_offset = 44, temperature_offset = 36 };
#else
#define NEXT_MEMBER field_48
#define TEMP_MEMBER field_40
enum { next_offset = 48, temperature_offset = 40 };
#endif

static bool tracing_list;
static unsigned freed_count;
static void *freed[8];

static void record_node(void *block) {
    if (!block || freed_count == 8) {
        fputs("Unexpected free in release\n", stderr);
        exit(1);
    }
    freed[freed_count++] = block;
}

_Static_assert(offsetof(struct node_find, field_4) == 4, "id offset");
_Static_assert(offsetof(struct node_find, NEXT_MEMBER) == next_offset, "link offset");
_Static_assert(offsetof(struct node_average_temperature, TEMP_MEMBER) == temperature_offset, "temperature offset");
_Static_assert(offsetof(struct node_average_temperature, NEXT_MEMBER) == next_offset, "average link offset");
_Static_assert(offsetof(struct node_release, NEXT_MEMBER) == next_offset, "release link offset");

static const char *compare_lists(unsigned i, int id) {
    static const double values[] = {
        -0.0, 0.0, 0x1p-1074, -0x1p-1022, 4.5, 0x1p53, 1.0, -0x1p53,
        0.1, 0.2, 0.3, -13.625, 0x1p100, 0x1p-40, -0x1p100, -1.0
    };
    struct specimen nodes[8] = {0};
    struct node_find recovered[8] = {0};
    struct node_average_temperature temperatures[8] = {0};
    struct node_release cleanup[8] = {0};
    unsigned size = i % 9;
    unsigned first = i & 7;
    for (unsigned j = 0; j < size; ++j) {
        unsigned slot = (first + 3 * j) & 7;
        nodes[slot].id = (uint32_t)id + j % 5;
        recovered[slot].field_4 = (int)nodes[slot].id;
        double value = i < 4096 ? values[(i / 9 + j) & 15] : (double)id / (j + 1);
        nodes[slot].temperature = temperatures[slot].TEMP_MEMBER = value;
        if (j + 1 < size) {
            unsigned next = (slot + 3) & 7;
            nodes[slot].next = &nodes[next];
            recovered[slot].NEXT_MEMBER = &recovered[next];
            temperatures[slot].NEXT_MEMBER = &temperatures[next];
            cleanup[slot].NEXT_MEMBER = &cleanup[next];
        }
    }
    struct specimen *head = size ? &nodes[first] : NULL;
    uint32_t key = (uint32_t)id + (i / 9) % 7;
    struct specimen *expected = find(head, key);
    struct node_find *actual = recovered_find(size ? &recovered[first] : NULL, (int)key);
    if (actual != (expected ? &recovered[expected - nodes] : NULL)) return "find";
    double mean = average_temperature(head);
    double result = recovered_average_temperature(size ? &temperatures[first] : NULL);
    if (memcmp(&mean, &result, sizeof mean) != 0) return "average_temperature";

    tracing_list = true;
    freed_count = 0;
    release(head);
    if (freed_count != size) return "reference release";
    void *order[8];
    for (unsigned j = 0; j < size; ++j) order[j] = &cleanup[(struct specimen *)freed[j] - nodes];
    freed_count = 0;
    recovered_release(size ? &cleanup[first] : NULL);
    tracing_list = false;
    if (freed_count != size) return "release count";
    for (unsigned j = 0; j < size; ++j) if (freed[j] != order[j]) return "release order";
    return NULL;
}

#undef NEXT_MEMBER
#undef TEMP_MEMBER

static uint32_t next_word(uint32_t *state) {
    *state = *state * 1664525u + 1013904223u;
    return *state;
}

static void data_input(unsigned i, uint32_t *state, int *a, int *b, int *c) {
    static const int boundary[] = {
        INT_MIN, INT_MIN + 1, -999, -2, -1, 0, 1, 2, 3, 9, 10, 11, 99, 100, INT_MAX - 1, INT_MAX
    };
    *a = i < 4096 ? boundary[i & 15] : (int)next_word(state);
    *b = i < 4096 ? boundary[(i >> 4) & 15] : (int)next_word(state);
    *c = i < 4096 ? boundary[i >> 8] : (int)next_word(state);
}

static int64_t seconds_vector(unsigned i, int high, int low) {
    static const int64_t limits[] = {
        INT64_MIN, INT64_MIN + 1, INT64_MIN + 3599, INT64_MAX, INT64_MAX - 1,
        -3601, -3600, -3599, -61, -60, -59, -1, 0, 1, 59, 60, 61, 3599, 3600, 3601,
        INT32_MIN, INT32_MAX, -4294967296LL, 4294967296LL
    };
    if (i < sizeof limits / sizeof limits[0]) return limits[i];
    return (int64_t)((uint64_t)(uint32_t)high << 32 | (uint32_t)low);
}

static bool compare_seconds(unsigned i, int64_t total) {
    // Include aliases so moving a store past another one changes the result.
    static const unsigned outputs[][3] = {{0, 1, 2}, {0, 0, 2}, {0, 1, 0}, {0, 1, 1}, {0, 0, 0}};
    const unsigned *slot = outputs[i < 4096 ? 0 : i % 5];
    int expected[3] = {INT_MAX, INT_MIN, -1234};
    int actual[3];
    memcpy(actual, expected, sizeof actual);
    split_seconds(total, &expected[slot[0]], &expected[slot[1]], &expected[slot[2]]);
    recovered_split_seconds(total, &actual[slot[0]], &actual[slot[1]], &actual[slot[2]]);
    return memcmp(actual, expected, sizeof actual) == 0;
}

// Include every valid selector, the first out-of-range one and the
// unsigned boundary. An additional selector spans the whole word.
static const char *compare_data(unsigned i, int a, int b, int c) {
    if (!compare_seconds(i, seconds_vector(i, a, b))) return "split_seconds";
    if (recovered_matrix_sum(a) != matrix_sum(a)) return "matrix_sum";
    if ((uint32_t)recovered_swap_bytes((uint32_t)a) != swap_bytes((uint32_t)a)) return "swap_bytes";
    unsigned selector = i % 6;
    if (selector == 4) selector = UINT_MAX;
    if (selector == 5) selector = (unsigned)c;
    if (recovered_apply(selector, a, b) != apply(selector, a, b)) return "apply";
    unsigned organ = i % 12;
    if (organ == 10) organ = UINT_MAX;
    if (organ == 11) organ = (unsigned)c;
    const char *label = recovered_organ_name(organ);
    if (!label || strcmp(label, organ_name((enum organ)organ)) != 0) return "organ_name";
    return compare_lists(i, a);
}
