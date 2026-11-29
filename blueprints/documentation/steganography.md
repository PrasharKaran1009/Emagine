# C++ Steganography Engine Specification

## 1. Core Design & Concepts
The steganography engine is implemented in [backend/encoding/steganography.cpp](file:///c:/Users/karan/Desktop/Knot-verse/Emagine/backend/encoding/steganography.cpp). It operates directly on flat, uncompressed RGB interleaved byte buffers.

### Channel Layout
Given an image of dimensions $W \times H$:
$$\text{Total Channels} = W \times H \times 3$$
- Channel index $k$:
  - Pixel index: $\lfloor k / 3 \rfloor$
  - Color channel: $k \pmod 3$ ($0 \rightarrow \text{Red}, 1 \rightarrow \text{Green}, 2 \rightarrow \text{Blue}$)

## 2. Memory & Bit-Plane Mapping

```
Channel Index:  0  ... 15 | 16               ... total_channels - 10 | total_channels - 9 ... total_channels - 1
              ┌───────────┬──────────────────────────────────────────┬─────────────────────────────────────────┐
Layer 0:      │  Header   │            Message Payload               │               Watermark                 │
(LSB bit 0)   │ (16 bits) │               (Layer 0)                  │             ("\0\0Emagine")             │
              ├───────────┼──────────────────────────────────────────┤             (Raw Bytes 0-255)           │
Layer 1:      │  Payload  │            Message Spillover             │                                         │
(LSB bit 1)   │ (Spill)   │               (Layer 1)                  │                                         │
              └───────────┴──────────────────────────────────────────┴─────────────────────────────────────────┘
```

## 3. Embedding Protocol
1. **Watermark / Integrity Check**:
   - The trailing 9 channels store `\0\0Emagine`.
   - Written directly as raw byte values (`uint8_t`), overwriting the original channel content.
   - Verified before decoding to ensure the file carries an Emagine payload.
2. **Length Header**:
   - Encodes a 16-bit integer representing the exact bit length of the secret text.
   - Stored in Layer 0 of channels $0$ through $15$.
   - Maximum bit length: $2^{16} - 1 = 65,535$ bits ($\sim 8,191$ ASCII characters).
3. **Payload & Automatic Spillover**:
   - Begins at channel $16$, Layer 0.
   - Writes bits sequentially up to `safeChannelsLimit` ($\text{total\_channels} - 9$).
   - If message length exceeds Layer 0 capacity, the write index wraps back to channel $0$ on **Layer 1** (Bit 1 of each byte: `val |= (1 << 1)`).
   - This doubles the available payload capacity while preserving near-zero visual distortion.

## 4. Bridge Performance Optimization
Current bridge marshals via temporary files:
`PIL Image -> .bin file on disk -> C++ subprocess -> .bin file on disk -> PIL Image`

**Optimized In-Memory Stream Target**:
Use standard OS pipes (`stdin`/`stdout`) or Python CFFI/PyBind11:
`subprocess.Popen([STEG_BIN, ...], stdin=PIPE, stdout=PIPE)`
Eliminating disk I/O cuts latency by $>70\%$ on NVMe/SSD and eliminates ephemeral disk cleanup.
