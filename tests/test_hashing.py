"""Tests for hashing functions: hash_partial, hash_full."""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mediasweep_pro as msp


class TestHashPartial:
    def test_returns_tuple_of_path_and_hex(self, tmp_path):
        f = tmp_path / "test.bin"
        f.write_bytes(b"hello world" * 100)
        path, digest = msp.hash_partial(str(f))
        assert path == str(f)
        assert isinstance(digest, str)
        assert len(digest) > 0

    def test_identical_files_same_hash(self, tmp_path):
        content = b"duplicate content" * 1000
        f1 = tmp_path / "a.bin"
        f2 = tmp_path / "b.bin"
        f1.write_bytes(content)
        f2.write_bytes(content)
        _, h1 = msp.hash_partial(str(f1))
        _, h2 = msp.hash_partial(str(f2))
        assert h1 == h2

    def test_different_files_different_hash(self, tmp_path):
        f1 = tmp_path / "a.bin"
        f2 = tmp_path / "b.bin"
        f1.write_bytes(b"content A" * 1000)
        f2.write_bytes(b"content B" * 1000)
        _, h1 = msp.hash_partial(str(f1))
        _, h2 = msp.hash_partial(str(f2))
        assert h1 != h2

    def test_with_data_parameter(self, tmp_path):
        data = b"preloaded data" * 100
        f = tmp_path / "dummy.bin"
        f.write_bytes(b"ignored")  # file content should be ignored
        path, digest = msp.hash_partial(str(f), data=data)
        assert path == str(f)
        assert isinstance(digest, str)

    def test_data_parameter_only_reads_partial_bytes(self):
        # Data larger than PARTIAL_BYTES should only hash first PARTIAL_BYTES
        big_data = b"x" * (msp.PARTIAL_BYTES + 10000)
        small_data = b"x" * msp.PARTIAL_BYTES
        _, h_big = msp.hash_partial("dummy", data=big_data)
        _, h_small = msp.hash_partial("dummy", data=small_data)
        assert h_big == h_small

    def test_small_file(self, tmp_path):
        f = tmp_path / "tiny.bin"
        f.write_bytes(b"tiny")
        path, digest = msp.hash_partial(str(f))
        assert path == str(f)
        assert len(digest) > 0


class TestHashFull:
    def test_returns_tuple_of_path_and_hex(self, tmp_path):
        f = tmp_path / "test.bin"
        f.write_bytes(b"full hash test" * 100)
        path, digest = msp.hash_full(str(f))
        assert path == str(f)
        assert isinstance(digest, str)

    def test_identical_files_same_hash(self, tmp_path):
        content = b"same content for full hash" * 500
        f1 = tmp_path / "a.bin"
        f2 = tmp_path / "b.bin"
        f1.write_bytes(content)
        f2.write_bytes(content)
        _, h1 = msp.hash_full(str(f1))
        _, h2 = msp.hash_full(str(f2))
        assert h1 == h2

    def test_different_files_different_hash(self, tmp_path):
        f1 = tmp_path / "a.bin"
        f2 = tmp_path / "b.bin"
        f1.write_bytes(b"alpha" * 500)
        f2.write_bytes(b"bravo" * 500)
        _, h1 = msp.hash_full(str(f1))
        _, h2 = msp.hash_full(str(f2))
        assert h1 != h2

    def test_with_data_parameter(self):
        data = b"memory data" * 100
        path, digest = msp.hash_full("fake_path", data=data)
        assert path == "fake_path"
        assert isinstance(digest, str)

    def test_full_hash_differs_from_partial_for_large_file(self, tmp_path):
        # File larger than PARTIAL_BYTES should have different partial vs full hash
        content = b"z" * (msp.PARTIAL_BYTES * 2)
        # Append different data after PARTIAL_BYTES boundary
        content_extended = b"z" * msp.PARTIAL_BYTES + b"y" * msp.PARTIAL_BYTES
        f = tmp_path / "large.bin"
        f.write_bytes(content_extended)
        _, h_partial = msp.hash_partial(str(f))
        _, h_full = msp.hash_full(str(f))
        # They should differ because full hashes everything
        assert h_partial != h_full

    def test_reads_in_chunks(self, tmp_path):
        # File larger than FULL_CHUNK to ensure chunked reading works
        content = os.urandom(msp.FULL_CHUNK + 1024)
        f = tmp_path / "chunked.bin"
        f.write_bytes(content)
        path, digest = msp.hash_full(str(f))
        assert path == str(f)
        assert len(digest) > 0
